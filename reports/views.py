import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import FormView, DetailView, View, TemplateView, ListView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404, HttpResponseRedirect
from django.urls import reverse
from django.utils import timezone

from reports.forms import (
    FraudReportSubmissionForm,
    DisputeSubmissionForm,
    ReportModerationActionForm,
    DisputeResolutionForm,
    ComplainantRebuttalForm,
    ModeratorInfoRequestForm,
    InfoRequestFulfillForm,
)
from reports.models import FraudReport, ReportEvidence, Dispute, AuditLog, EvidenceDossier
from reports.services import (
    create_fraud_report,
    transition_report_state,
    file_dispute_for_report,
    resolve_dispute,
    submit_complainant_rebuttal,
    issue_moderator_info_request,
    fulfill_moderator_info_request,
)
from reports.storage_services import get_storage_service_for_provider, StorageError
from core.permissions import can_view_report, can_view_evidence, is_moderator, get_user_home_url
from core.rate_limiting import get_client_ip

logger = logging.getLogger(__name__)

class ReportCreateView(LoginRequiredMixin, FormView):
    """Authenticated view for submitting a new fraud report."""
    form_class = FraudReportSubmissionForm
    template_name = 'reports/create_report.html'

    def dispatch(self, request, *args, **kwargs):
        # LoginRequiredMixin handles unauthenticated users via super().
        if request.user.is_authenticated:
            from payments.services import check_user_entitlement
            allowed, reason, details = check_user_entitlement(request.user, service='fraud_report')
            if not allowed and reason == 'service_restricted':
                messages.error(
                    request,
                    details.get('message', "Access to Fraud Crime Reporting has been restricted for your account by platform administration.")
                )
                return redirect(get_user_home_url(request.user))

            from core.permissions import can_user_publish_reports
            can_pub = can_user_publish_reports(request.user)
            if not can_pub:
                messages.warning(
                    request,
                    can_pub.reason or "You must complete account verification before submitting a community report."
                )
                return redirect(reverse('users:profile') + '?tab=verification')
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial() if hasattr(super(), 'get_initial') else {}
        merchant_slug = self.request.GET.get('merchant_slug', '').strip()
        if merchant_slug:
            from payments.models import MerchantProfile
            merchant = MerchantProfile.objects.filter(store_slug__iexact=merchant_slug).first()
            if merchant:
                initial['subject_name'] = merchant.store_name
                initial['subject_type'] = 'business' if merchant.merchant_type in ('business', 'cac_business') else 'individual'
                initial['suspect_bank_name'] = merchant.bank_name
                initial['suspect_bank_account'] = merchant.bank_account
                initial['suspect_phone'] = merchant.whatsapp_number
                initial['suspect_state'] = merchant.operating_state
                initial['suspect_city'] = merchant.city_town
                initial['title'] = f"Merchant Order Dispute: {merchant.store_name}"
        return initial

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from payments.models import NigerianBank, MerchantProfile
        ctx['nigerian_banks'] = NigerianBank.objects.filter(is_active=True).order_by('name')
        merchant_slug = self.request.GET.get('merchant_slug', '').strip()
        if merchant_slug:
            ctx['verified_merchant'] = MerchantProfile.objects.filter(store_slug__iexact=merchant_slug).first()
        return ctx

    def form_valid(self, form):
        try:
            report = create_fraud_report(
                reporter=self.request.user,
                subject_name=form.cleaned_data['subject_name'],
                subject_type=form.cleaned_data['subject_type'],
                title=form.cleaned_data['title'],
                allegation=form.cleaned_data['allegation'],
                incident_date=form.cleaned_data.get('incident_date'),
                evidence_file=form.cleaned_data.get('evidence_file'),
                evidence_type=form.cleaned_data.get('evidence_type'),
                evidence_description=form.cleaned_data.get('evidence_description', ''),
                suspect_phone=form.cleaned_data.get('suspect_phone'),
                suspect_bank_account=form.cleaned_data.get('suspect_bank_account'),
                suspect_bank_name=form.cleaned_data.get('suspect_bank_name'),
                suspect_cac_number=form.cleaned_data.get('suspect_cac_number'),
                suspect_email=form.cleaned_data.get('suspect_email'),
                suspect_location=form.cleaned_data.get('suspect_location'),
                suspect_state=form.cleaned_data.get('suspect_state'),
                suspect_city=form.cleaned_data.get('suspect_city'),
            )

            # Check if dispute is against an authenticated verified merchant
            merchant_slug = self.request.POST.get('merchant_slug', '').strip() or self.request.GET.get('merchant_slug', '').strip()
            from payments.models import MerchantProfile
            merchant = None
            if merchant_slug:
                merchant = MerchantProfile.objects.filter(store_slug__iexact=merchant_slug).first()
            elif form.cleaned_data.get('suspect_bank_account'):
                merchant = MerchantProfile.objects.filter(bank_account=form.cleaned_data['suspect_bank_account']).first()

            if merchant and merchant.status == 'active':
                merchant.status = 'disputed'
                merchant.save(update_fields=['status', 'updated_at'])
                try:
                    from notifications.services import dispatch_notification
                    from notifications.email_templates import build_merchant_dispute_opened
                    subj, html_b, txt_b = build_merchant_dispute_opened(
                        store_name=merchant.store_name,
                        username=merchant.user.get_full_name() or merchant.user.username,
                        reference_number=report.reference_number,
                        report_title=report.title or "",
                        amount_lost=f"NGN {report.amount_lost:,.2f}" if report.amount_lost else "",
                        reporter_allegation=report.allegation[:300] if getattr(report, 'allegation', None) else "",
                    )
                    dispatch_notification(
                        recipient=merchant.user,
                        event_type='DISPUTE_OPENED',
                        force_email=True,
                        title=f"Customer Dispute Filed Against Store ({merchant.store_name})",
                        body=f"A customer transaction dispute ({report.reference_number}) was filed regarding your store '{merchant.store_name}'. Please review and resolve promptly.",
                        object_reference=f"report:{report.reference_number}",
                        subject=subj,
                        html_body=html_b,
                        text_body=txt_b,
                    )
                except Exception as notif_err:
                    logger.warning(f"Could not dispatch merchant dispute notification: {notif_err}")

            return redirect('reports:detail', reference_number=report.reference_number)
        except StorageError as e:
            logger.error("ReportCreateView: StorageError during submission: %s", str(e))
            form.add_error(
                'evidence_file',
                "Evidence file upload failed. Please verify storage settings or try uploading again."
            )
            return self.form_invalid(form)

class MyReportsListView(LoginRequiredMixin, ListView):
    """
    Dedicated view for authenticated citizens/reporters to list,
    track, and add further documentary evidence to their submitted fraud reports.
    """
    model = FraudReport
    template_name = 'reports/my_reports.html'
    context_object_name = 'reports'
    paginate_by = 15

    def get_queryset(self):
        return (
            FraudReport.objects.filter(reporter=self.request.user)
            .select_related('target_subject')
            .prefetch_related('evidence_files')
            .order_by('-created_at')
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        base_qs = FraudReport.objects.filter(reporter=self.request.user)
        ctx['total_count'] = base_qs.count()
        ctx['review_count'] = base_qs.filter(state__in=['submitted', 'under_review']).count()
        ctx['published_count'] = base_qs.filter(state='published').count()
        ctx['resolved_count'] = base_qs.filter(state__in=['resolved', 'disputed']).count()
        return ctx



class MyDisputesListView(LoginRequiredMixin, ListView):
    """
    Lists all reports and allegations filed against the authenticated user or their entity.
    Provides clear visibility into 7-day fair-hearing notices, dispute statuses, and response actions.
    """
    model = FraudReport
    template_name = 'reports/my_disputes.html'
    context_object_name = 'reports'
    paginate_by = 15

    def get_queryset(self):
        from reports.services import get_reports_against_user_queryset
        from django.db.models import Q
        qs = get_reports_against_user_queryset(self.request.user)

        status_filter = self.request.GET.get('status', '').strip()
        search_query = self.request.GET.get('q', '').strip()

        if status_filter == 'action_required':
            user_disputed_report_ids = Dispute.objects.filter(disputant=self.request.user).values_list('report_id', flat=True)
            qs = qs.filter(state__in=['submitted', 'under_review', 'published']).exclude(id__in=user_disputed_report_ids)
        elif status_filter == 'disputed':
            user_disputed_report_ids = Dispute.objects.filter(disputant=self.request.user).values_list('report_id', flat=True)
            qs = qs.filter(id__in=user_disputed_report_ids)
        elif status_filter in ('resolved', 'rejected', 'restricted'):
            qs = qs.filter(state__in=['resolved', 'restricted'])

        if search_query:
            qs = qs.filter(
                Q(reference_number__icontains=search_query) |
                Q(title__icontains=search_query) |
                Q(allegation__icontains=search_query)
            )

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from reports.services import get_reports_against_user_queryset
        base_qs = get_reports_against_user_queryset(self.request.user)
        user_disputes = Dispute.objects.filter(disputant=self.request.user)
        disputed_ids = set(user_disputes.values_list('report_id', flat=True))

        ctx['total_count'] = base_qs.count()
        ctx['action_required_count'] = base_qs.filter(state__in=['submitted', 'under_review', 'published']).exclude(id__in=disputed_ids).count()
        ctx['disputed_count'] = base_qs.filter(id__in=disputed_ids).count()
        ctx['resolved_count'] = base_qs.filter(state__in=['resolved', 'restricted']).count()
        ctx['status_filter'] = self.request.GET.get('status', '').strip()
        ctx['search_query'] = self.request.GET.get('q', '').strip()
        return ctx


class ReportDetailView(DetailView):
    """Public/reporter/moderator view for a single fraud report."""
    model = FraudReport
    template_name = 'reports/report_detail.html'
    context_object_name = 'report'

    def get_object(self, queryset=None):
        ref = self.kwargs.get('reference_number')
        report = get_object_or_404(FraudReport, reference_number=ref)
        if not can_view_report(self.request.user, report):
            raise PermissionDenied("You do not have permission to view this report.")
        return report

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['is_moderator'] = is_moderator(self.request.user)
        user_has_disputed = (
            self.request.user.is_authenticated
            and self.object.disputes.filter(disputant=self.request.user).exists()
        )
        ctx['user_has_disputed'] = user_has_disputed
        ctx['can_dispute'] = (
            self.request.user.is_authenticated
            and self.request.user != self.object.reporter
            and self.object.complainant_rebuttal is None
            and not user_has_disputed
            and (
                self.object.state in ('published', 'submitted', 'under_review', 'disputed')
            )
        )
        ctx['disputes'] = self.object.disputes.all().select_related('disputant').order_by('created_at')
        # Extract suspect context from initial audit log if present
        init_log = self.object.audit_logs.filter(action="REPORT_SUBMITTED").first()
        if init_log and isinstance(init_log.details, dict):
            ctx['suspect_context'] = init_log.details.get('suspect_context', {})
        else:
            ctx['suspect_context'] = {}

        # Merchant Profile & Commercial Dispute Context
        from payments.merchant_views import find_merchant_for_report
        disputed_merchant = find_merchant_for_report(self.object)
        is_merchant_dispute = (disputed_merchant is not None) or ('merchant order dispute' in (self.object.title or '').lower())
        is_accused_merchant = (
            self.request.user.is_authenticated
            and disputed_merchant is not None
            and disputed_merchant.user_id == self.request.user.id
        )
        ctx['disputed_merchant'] = disputed_merchant
        ctx['is_merchant_dispute'] = is_merchant_dispute
        ctx['is_accused_merchant'] = is_accused_merchant

        # Determine context-aware back navigation
        src = self.request.GET.get('src', '').strip()
        referer = self.request.META.get('HTTP_REFERER', '')
        user = self.request.user

        if src == 'misconduct' or '/employer/misconduct' in referer:
            back_url = reverse('employer:staff_misconduct_list')
            back_label = "Misconduct Reports"
        elif src == 'disputes' or '/reports/my-disputes' in referer or is_accused_merchant:
            back_url = reverse('reports:my_disputes')
            back_label = "Disputes & Allegations"
        elif src == 'my_reports' or '/reports/my-reports' in referer:
            back_url = reverse('reports:my_reports')
            back_label = "My Submitted Reports"
        elif src == 'admin' or '/admin-portal' in referer:
            back_url = reverse('admin_portal:overview')
            back_label = "Admin Portal"
        elif self.object.is_misconduct:
            if user.is_authenticated and (getattr(user, 'role', '') in ('employer', 'agency', 'business') or user.is_staff):
                back_url = reverse('employer:staff_misconduct_list')
                back_label = "Misconduct Reports"
            elif user.is_authenticated:
                back_url = reverse('dashboard:index')
                back_label = "Dashboard"
            else:
                back_url = reverse('home')
                back_label = "Home"
        else:
            if user.is_authenticated:
                if user.is_superuser or user.is_staff or getattr(user, 'role', '') in ('moderator', 'officer'):
                    back_url = reverse('admin_portal:overview')
                    back_label = "Admin Portal"
                else:
                    back_url = reverse('reports:my_reports')
                    back_label = "My Submitted Reports"
            else:
                back_url = reverse('home')
                back_label = "Home"

        ctx['back_url'] = back_url
        ctx['back_label'] = back_label

        # Due Process: Rebuttal & Interlocutory Info Requests context
        ctx['complainant_rebuttal'] = self.object.complainant_rebuttal
        ctx['can_submit_rebuttal'] = self.object.can_submit_rebuttal and (self.request.user == self.object.reporter)
        ctx['pending_info_request'] = self.object.pending_info_request_for_user(self.request.user)
        ctx['moderator_info_requests'] = self.object.moderator_info_requests if is_moderator(self.request.user) else []
        ctx['fulfill_form'] = InfoRequestFulfillForm()
        if is_moderator(self.request.user):
            ctx['info_request_form'] = ModeratorInfoRequestForm()

        # Police & Bank Evidence Dossier Context
        from payments.models import SiteSettings
        from core.models import SiteConfiguration
        site_settings = SiteSettings.get()
        site_config = SiteConfiguration.get_solo()
        ctx['dossier_price'] = site_settings.get_service_price('police_dossier')
        ctx['is_dossier_free'] = site_settings.is_service_free('police_dossier') or ctx['dossier_price'] == 0
        ctx['active_dossier'] = self.object.active_dossier
        ctx['has_unlocked_dossier'] = self.object.has_unlocked_dossier
        ctx['has_evidence_and_amount'] = self.object.has_evidence_and_amount
        ctx['company_bank_name'] = getattr(site_config, 'company_bank_name', 'Zenith Bank')
        ctx['company_bank_account_name'] = getattr(site_config, 'company_bank_account_name', 'VerifyNG Limited')
        ctx['company_bank_account_number'] = getattr(site_config, 'company_bank_account_number', '')

        # Check Subscription Plan entitlement for active subscribers
        has_sub_entitlement = False
        sub_info = {}
        if self.request.user.is_authenticated and not ctx['is_dossier_free']:
            from payments.services import check_user_entitlement, get_active_subscription
            allowed, ent_reason, ent_details = check_user_entitlement(self.request.user, service='police_dossier', cost=1)
            active_sub = get_active_subscription(self.request.user)
            if allowed and (active_sub or ent_reason in ('subscribed', 'unlimited', 'service_free_granted', 'organization_service_free_granted')):
                has_sub_entitlement = True
                sub_info = {
                    'plan_name': active_sub.plan.name if (active_sub and active_sub.plan) else 'Subscription Plan',
                    'reason': ent_reason,
                    'details': ent_details,
                }
        ctx['has_sub_entitlement'] = has_sub_entitlement
        ctx['sub_info'] = sub_info
        ctx['is_reporter_or_staff'] = (
            self.request.user.is_authenticated and (
                self.request.user == self.object.reporter or
                self.request.user.is_staff or
                is_moderator(self.request.user)
            )
        )
        ctx['can_reporter_resolve'] = (
            self.request.user.is_authenticated and (
                self.request.user == self.object.reporter or self.request.user.is_staff
            ) and self.object.state in ('submitted', 'under_review', 'published', 'disputed')
        )

        return ctx

class EvidenceDownloadView(View):
    """
    Secure evidence download view.
    Enforces can_view_evidence() RBAC check before ANY file access.
    Routes Cloudinary evidence through signed private URLs.
    Routes local evidence through Django FileResponse.
    """
    def get(self, request, evidence_id):
        evidence = get_object_or_404(ReportEvidence, id=evidence_id)

        if not can_view_evidence(request.user, evidence):
            raise PermissionDenied("You do not have permission to access this evidence file.")

        provider = evidence.storage_provider or 'local'
        as_attachment = request.GET.get('download') == '1'

        if provider == 'local':
            if not evidence.file:
                raise Http404("Evidence file reference is missing.")
            try:
                if not evidence.file.storage.exists(evidence.file.name):
                    raise Http404("Evidence file not found in local storage.")
                response = FileResponse(evidence.file.open('rb'), as_attachment=as_attachment)
                response['X-Frame-Options'] = 'SAMEORIGIN'
                return response
            except Http404:
                raise
            except Exception as e:
                logger.error("Local evidence file open failed: %s", type(e).__name__)
                raise Http404("Evidence file could not be served.")

        if not evidence.storage_public_id or not evidence.storage_resource_type or not evidence.storage_format:
            logger.error("Cloud evidence record id=%s missing storage metadata.", evidence.id)
            raise Http404("Evidence file metadata is incomplete.")

        try:
            storage = get_storage_service_for_provider(provider)
            signed_url = storage.generate_signed_url(
                public_id=evidence.storage_public_id,
                format=evidence.storage_format,
                resource_type=evidence.storage_resource_type,
                expires_in_seconds=300,
                attachment=as_attachment
            )
            return HttpResponseRedirect(signed_url)
        except StorageError as e:
            logger.error("Evidence download StorageError for id=%s: %s", evidence.id, str(e))
            raise Http404("Evidence file could not be retrieved at this time.")


class DisputeCounterEvidenceView(LoginRequiredMixin, View):
    """
    Safely serves counter-evidence uploaded by the accused party in a dispute.
    Accessible to administrators, moderators, the disputant, accused store owner, and original reporter.
    """
    def get(self, request, dispute_id):
        dispute = get_object_or_404(
            Dispute.objects.select_related('report', 'disputant', 'report__reporter', 'report__target_subject'),
            id=dispute_id
        )

        is_staff_or_mod = is_moderator(request.user) or request.user.is_staff or request.user.is_superuser
        from payments.merchant_views import find_merchant_for_report
        disputed_merchant = find_merchant_for_report(dispute.report)
        is_merchant_owner = bool(disputed_merchant and disputed_merchant.user_id == request.user.id)
        is_party = (request.user == dispute.disputant or request.user == dispute.report.reporter or is_merchant_owner)
        if not (is_staff_or_mod or is_party):
            raise PermissionDenied("You do not have permission to view this counter-evidence.")

        if not dispute.counter_evidence:
            raise Http404("No counter-evidence file was attached to this dispute.")

        as_attachment = request.GET.get('download') == '1'
        url = getattr(dispute.counter_evidence, 'url', '')

        # If hosted on Cloudinary / CDN, redirect directly for fast browser preview unless forced download
        if url and (url.startswith('http://') or url.startswith('https://')) and not as_attachment:
            return redirect(url)

        try:
            from django.core.files.storage import FileSystemStorage
            if isinstance(getattr(dispute.counter_evidence, 'storage', None), FileSystemStorage):
                if not dispute.counter_evidence.storage.exists(dispute.counter_evidence.name):
                    raise Http404("Counter-evidence file not found on local storage.")

            response = FileResponse(dispute.counter_evidence.open('rb'), as_attachment=as_attachment)
            response['X-Frame-Options'] = 'SAMEORIGIN'
            return response
        except Http404:
            raise
        except Exception as e:
            logger.error("Failed to serve counter-evidence for dispute id=%s: %s", dispute_id, e)
            if url and (url.startswith('http://') or url.startswith('https://')):
                return redirect(url)
            raise Http404("Could not read counter-evidence file.")



class EvidenceUploadView(LoginRequiredMixin, View):
    """
    Allows the original reporter to upload additional evidence files
    to their own report, provided it is still in an open state.
    Allowed states: submitted, under_review.
    """
    ALLOWED_STATES = {'submitted', 'under_review', 'disputed'}
    ALLOWED_MIME_TYPES = {
        'image/jpeg', 'image/png', 'image/webp',
        'application/pdf',
    }
    MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

    def post(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)

        # Ownership check
        if report.reporter != request.user:
            raise PermissionDenied("You do not have permission to add evidence to this report.")

        # State check
        if report.state not in self.ALLOWED_STATES:
            messages.error(request, "Evidence can only be added while the report is under review or disputed.")
            return HttpResponseRedirect(report.get_absolute_url() if hasattr(report, 'get_absolute_url') else f'/reports/{reference_number}/')

        uploaded_file = request.FILES.get('evidence_file')
        if not uploaded_file:
            messages.error(request, "Please select a file to upload.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        # File size check
        if uploaded_file.size > self.MAX_FILE_SIZE_BYTES:
            messages.error(request, "File size must be 10 MB or less.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        # MIME type check
        if uploaded_file.content_type not in self.ALLOWED_MIME_TYPES:
            messages.error(request, "Only JPEG, PNG, WebP images and PDF files are accepted.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        file_type = request.POST.get('file_type', 'other')
        description = request.POST.get('description', '').strip()[:255]

        ReportEvidence.objects.create(
            report=report,
            file=uploaded_file,
            file_type=file_type,
            description=description,
            is_confidential=True,
            storage_provider='local',
        )

        messages.success(request, "Evidence uploaded successfully.")
        return HttpResponseRedirect(f'/reports/{reference_number}/')


class SubjectPhotoUploadView(LoginRequiredMixin, View):
    """
    Allows the original reporter to upload a single photo of the subject
    (scammer/person named in the report), displayed on the report detail card.
    Replaces any existing subject photo.
    Allowed states: submitted, under_review.
    """
    ALLOWED_STATES = {'submitted', 'under_review'}
    ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
    MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

    def post(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)

        # Ownership check
        if report.reporter != request.user:
            raise PermissionDenied("You do not have permission to update this report.")

        # State check
        if report.state not in self.ALLOWED_STATES:
            messages.error(request, "The subject photo can only be updated while the report is under review.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        uploaded_file = request.FILES.get('subject_photo')
        if not uploaded_file:
            messages.error(request, "Please select a photo to upload.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        # File size check
        if uploaded_file.size > self.MAX_FILE_SIZE_BYTES:
            messages.error(request, "Photo must be 5 MB or less.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        # MIME type check
        if uploaded_file.content_type not in self.ALLOWED_MIME_TYPES:
            messages.error(request, "Only JPEG, PNG, or WebP images are accepted for the subject photo.")
            return HttpResponseRedirect(f'/reports/{reference_number}/')

        subject = report.target_subject
        # Delete old photo file from storage before replacing
        if subject.photo:
            subject.photo.delete(save=False)

        subject.photo = uploaded_file
        subject.save(update_fields=['photo'])

        messages.success(request, "Subject photo uploaded successfully.")
        return HttpResponseRedirect(f'/reports/{reference_number}/')


class DisputeCreateView(LoginRequiredMixin, FormView):
    """View for filing a right-of-response dispute against a published report."""
    form_class = DisputeSubmissionForm
    template_name = 'reports/dispute_form.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            from core.permissions import is_profile_verified
            verified, v_msg = is_profile_verified(request.user)
            if not verified:
                messages.warning(
                    request,
                    v_msg or "You must verify your account before submitting an official dispute affidavit."
                )
                return redirect(reverse('users:profile') + '?tab=verification')
        self.report = get_object_or_404(FraudReport, reference_number=kwargs['reference_number'])
        # Disallow reporter from disputing their own report
        if request.user.is_authenticated and self.report.reporter == request.user:
            messages.warning(request, "You cannot file a right-of-response dispute against a report you submitted.")
            return redirect('reports:detail', reference_number=self.report.reference_number)
        # Disallow dispute if pleadings are closed following complainant final rebuttal
        if self.report.complainant_rebuttal is not None:
            messages.warning(
                request,
                "Pleadings are officially closed on this report following the complainant's final rebuttal. "
                "The case is currently under compliance adjudication."
            )
            return redirect('reports:detail', reference_number=self.report.reference_number)
        # Disallow second dispute if respondent already submitted their defense (Strict 1-shot)
        if request.user.is_authenticated and self.report.disputes.filter(disputant=request.user).exists():
            messages.warning(
                request,
                "You have already submitted your defense statement for this report. "
                "Additional evidence can only be submitted if requested by a compliance moderator."
            )
            return redirect('reports:detail', reference_number=self.report.reference_number)
        # Allow employee response/dispute during 7-day fair-hearing notice, when published, or subsequent addenda while disputed
        if self.report.state not in ('published', 'submitted', 'under_review', 'disputed'):
            messages.error(request, f"This report is currently {self.report.get_state_display().lower()} and cannot be disputed.")
            return redirect('reports:detail', reference_number=self.report.reference_number)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['report'] = self.report
        ctx['existing_disputes'] = self.report.disputes.all().select_related('disputant').order_by('created_at')
        init_log = self.report.audit_logs.filter(action="REPORT_SUBMITTED").first()
        if init_log and isinstance(init_log.details, dict):
            ctx['suspect_context'] = init_log.details.get('suspect_context', {})
        else:
            ctx['suspect_context'] = {}
        return ctx

    def form_valid(self, form):
        ip_addr = get_client_ip(self.request)
        file_dispute_for_report(
            report=self.report,
            disputant=self.request.user,
            reason=form.cleaned_data['reason'],
            counter_evidence=form.cleaned_data.get('counter_evidence'),
            ip_address=ip_addr
        )
        messages.success(self.request, f"Dispute submitted successfully for report {self.report.reference_number}.")
        return redirect('reports:detail', reference_number=self.report.reference_number)


class ModerationQueueView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    """Moderator desk: lists reports and disputes awaiting review."""
    template_name = 'reports/moderation_queue.html'

    def test_func(self):
        return is_moderator(self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['pending_reports'] = (
            FraudReport.objects.filter(state__in=['submitted', 'under_review'])
            .select_related('target_subject', 'reporter')
            .order_by('-created_at')
        )
        ctx['published_reports'] = (
            FraudReport.objects.filter(state='published')
            .select_related('target_subject', 'reporter')
            .order_by('-created_at')[:20]
        )
        ctx['open_disputes'] = (
            Dispute.objects.filter(status__in=['opened', 'under_review'])
            .select_related('report', 'disputant', 'report__target_subject')
            .order_by('-created_at')
        )
        ctx['moderation_form'] = ReportModerationActionForm()
        ctx['resolution_form'] = DisputeResolutionForm()
        return ctx


class ReportModerationTransitionView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Moderator action handler for transitioning a report's lifecycle state."""
    def test_func(self):
        return is_moderator(self.request.user)

    def post(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)
        form = ReportModerationActionForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            notes = form.cleaned_data.get('moderation_notes', '')
            ip_addr = get_client_ip(request)

            transition_report_state(
                report=report,
                new_state=action,
                actor=request.user,
                ip_address=ip_addr,
                moderation_notes=notes
            )
            messages.success(request, f"Report {report.reference_number} transitioned to {action.upper()}.")
        else:
            for error_list in form.errors.values():
                for error in error_list:
                    messages.error(request, error)

        return redirect('reports:moderation_queue')


class DisputeResolveView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Moderator action handler for adjudicating an open dispute."""
    def test_func(self):
        return is_moderator(self.request.user)

    def post(self, request, dispute_id):
        dispute = get_object_or_404(Dispute, id=dispute_id)
        form = DisputeResolutionForm(request.POST)
        if form.is_valid():
            resolution = form.cleaned_data['resolution']
            notes = form.cleaned_data['resolution_notes']
            ip_addr = get_client_ip(request)

            resolve_dispute(
                dispute=dispute,
                outcome=resolution,
                actor=request.user,
                resolution_notes=notes,
                ip_address=ip_addr
            )
            messages.success(request, f"Dispute #{dispute.id} was {resolution.upper()}.")
        else:
            for error_list in form.errors.values():
                for error in error_list:
                    messages.error(request, error)

        return redirect('reports:moderation_queue')


class ReportReporterResolveView(LoginRequiredMixin, View):
    """
    Enables the original complainant (or staff) to formally certify that the accused merchant
    or respondent has amicably resolved the matter (e.g. delivered missing orders, refunded payment).
    Transitions the report to 'resolved' and restores the merchant trust seal if no other disputes are open.
    """
    def post(self, request, reference_number, *args, **kwargs):
        report = get_object_or_404(FraudReport, reference_number=reference_number)

        # Enforce that only the original complainant or staff can confirm satisfaction & resolution
        if report.reporter != request.user and not request.user.is_staff:
            raise PermissionDenied("Only the original reporter can confirm dispute resolution.")

        if report.state not in ('submitted', 'under_review', 'published', 'disputed'):
            messages.warning(request, f"This case is currently '{report.get_state_display()}' and cannot be resolved.")
            return redirect('reports:detail', reference_number=report.reference_number)

        resolution_notes = request.POST.get('resolution_notes', '').strip()
        if not resolution_notes:
            resolution_notes = "Customer confirmed that the transaction dispute was settled satisfactorily."

        ip_addr = get_client_ip(request)

        # Formally transition report to 'resolved'
        transition_report_state(
            report=report,
            new_state='resolved',
            actor=request.user,
            ip_address=ip_addr,
            moderation_notes=f"Dispute settled by complainant: {resolution_notes}"
        )

        # Check if an associated MerchantProfile should be restored
        from payments.merchant_views import find_merchant_for_report, get_merchant_fraud_reports

        merchant = find_merchant_for_report(report)

        if merchant and merchant.status in ('disputed', 'under_dispute'):
            active_reports = get_merchant_fraud_reports(merchant).exclude(pk=report.pk)
            if not active_reports.exists():
                merchant.status = 'active'
                merchant.save(update_fields=['status', 'updated_at'])
                try:
                    from notifications.services import dispatch_notification
                    from notifications.email_templates import build_merchant_dispute_resolved
                    subj, html_b, txt_b = build_merchant_dispute_resolved(
                        store_name=merchant.store_name,
                        username=merchant.user.get_full_name() or merchant.user.username,
                        reference_number=report.reference_number,
                    )
                    dispatch_notification(
                        recipient=merchant.user,
                        event_type='DISPUTE_RESOLVED',
                        force_email=True,
                        title="Dispute Resolved & Seal Restored 🟢",
                        body=f"Dispute {report.reference_number} was marked as resolved by the customer. Your Verified Merchant Seal has been restored to Active.",
                        object_reference=f"merchant:{merchant.pk}",
                        subject=subj,
                        html_body=html_b,
                        text_body=txt_b,
                    )
                except Exception as notif_err:
                    logger.warning(f"Could not dispatch merchant restoration notification: {notif_err}")

        messages.success(request, f"Thank you! Dispute {report.reference_number} has been officially confirmed as Resolved and closed.")
        return redirect('reports:detail', reference_number=report.reference_number)


class RebuttalCreateView(LoginRequiredMixin, FormView):
    """
    Form view allowing the original complainant (Party A) to submit a formal 1-time
    rebuttal and counter-evidence in response to the respondent's defense statement.
    Enforces equality of arms and closes pleadings for final adjudication.
    """
    form_class = ComplainantRebuttalForm
    template_name = 'reports/rebuttal_form.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            from core.permissions import is_profile_verified
            verified, v_msg = is_profile_verified(request.user)
            if not verified:
                messages.warning(
                    request,
                    v_msg or "You must verify your account before submitting an official dispute affidavit."
                )
                return redirect(reverse('users:profile') + '?tab=verification')
        self.report = get_object_or_404(FraudReport, reference_number=kwargs['reference_number'])
        if self.report.reporter != request.user:
            messages.warning(request, "Only the original complainant can submit a rebuttal on this report.")
            return redirect('reports:detail', reference_number=self.report.reference_number)
        if not self.report.can_submit_rebuttal:
            messages.warning(request, "A rebuttal cannot be submitted for this report at this time.")
            return redirect('reports:detail', reference_number=self.report.reference_number)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['report'] = self.report
        ctx['disputes'] = self.report.disputes.all().select_related('disputant').order_by('created_at')
        init_log = self.report.audit_logs.filter(action="REPORT_SUBMITTED").first()
        if init_log and isinstance(init_log.details, dict):
            ctx['suspect_context'] = init_log.details.get('suspect_context', {})
        else:
            ctx['suspect_context'] = {}
        return ctx

    def form_valid(self, form):
        ip_addr = get_client_ip(self.request)
        try:
            submit_complainant_rebuttal(
                report=self.report,
                reporter=self.request.user,
                rebuttal_statement=form.cleaned_data['rebuttal_statement'],
                evidence_file=form.cleaned_data.get('rebuttal_evidence'),
                ip_address=ip_addr
            )
            messages.success(
                self.request,
                f"Your formal rebuttal for report {self.report.reference_number} has been recorded. "
                "Pleadings are now closed and the case is pending compliance adjudication."
            )
        except Exception as e:
            logger.error("Failed to submit rebuttal for %s: %s", self.report.reference_number, e)
            messages.error(self.request, f"Could not submit rebuttal: {e}")
        return redirect('reports:detail', reference_number=self.report.reference_number)


class ModeratorInfoRequestView(LoginRequiredMixin, UserPassesTestMixin, View):
    """
    Allows a compliance moderator to issue an interlocutory information request
    to either the complainant or respondent during report adjudication.
    """
    def test_func(self):
        return is_moderator(self.request.user)

    def post(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)
        form = ModeratorInfoRequestForm(request.POST)
        if form.is_valid():
            target_role = form.cleaned_data['target_role']
            title = form.cleaned_data.get('title')
            message = form.cleaned_data['message']
            ip_addr = get_client_ip(request)

            try:
                issue_moderator_info_request(
                    report=report,
                    moderator=request.user,
                    target_role=target_role,
                    message=message,
                    request_title=title,
                    ip_address=ip_addr,
                )
                messages.success(request, f"Information request dispatched to {target_role.capitalize()}.")
            except Exception as e:
                logger.error("Failed to issue info request on %s: %s", report.reference_number, e)
                messages.error(request, f"Could not dispatch request: {e}")
        else:
            for error_list in form.errors.values():
                for error in error_list:
                    messages.error(request, error)

        referer = request.META.get('HTTP_REFERER')
        if referer:
            return HttpResponseRedirect(referer)
        return redirect('reports:detail', reference_number=reference_number)


class InfoRequestFulfillView(LoginRequiredMixin, View):
    """
    Allows a requested party (complainant or respondent) to fulfill
    an active compliance moderator information request.
    """
    def post(self, request, reference_number, request_id):
        report = get_object_or_404(FraudReport, reference_number=reference_number)
        form = InfoRequestFulfillForm(request.POST, request.FILES)
        if form.is_valid():
            statement = form.cleaned_data['response_statement']
            file = form.cleaned_data.get('response_file')
            ip_addr = get_client_ip(request)

            try:
                fulfill_moderator_info_request(
                    report=report,
                    user=request.user,
                    request_id=request_id,
                    response_statement=statement,
                    evidence_file=file,
                    ip_address=ip_addr,
                )
                messages.success(request, "Your clarification and documents have been submitted to compliance moderators.")
            except Exception as e:
                logger.error("Failed to fulfill info request %s on %s: %s", request_id, reference_number, e)
                messages.error(request, f"Could not submit response: {e}")
        else:
            for error_list in form.errors.values():
                for error in error_list:
                    messages.error(request, error)

        return redirect('reports:detail', reference_number=reference_number)


class DossierPrepareView(LoginRequiredMixin, View):
    """
    Validation Gate: Allows complainant to supply amount_lost or upload
    an evidence file before generating the Police & Bank Evidence Dossier.
    """
    def post(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)
        if report.reporter != request.user and not request.user.is_staff and not is_moderator(request.user):
            raise PermissionDenied("You do not have authorization to prepare evidence for this report.")

        amount_str = request.POST.get('amount_lost', '').strip()
        evidence_file = request.FILES.get('evidence_file')
        evidence_type = request.POST.get('evidence_type', 'receipt')
        evidence_desc = request.POST.get('evidence_description', 'Transaction Proof for Evidence Dossier').strip()

        updated = False
        if amount_str:
            try:
                from decimal import Decimal
                clean_amount = Decimal(amount_str.replace(',', ''))
                if clean_amount > 0:
                    report.amount_lost = clean_amount
                    init_log = report.audit_logs.filter(action="REPORT_SUBMITTED").first()
                    if init_log and isinstance(init_log.details, dict):
                        ctx = init_log.details.get('suspect_context', {})
                        ctx['amount_lost'] = str(clean_amount)
                        init_log.details['suspect_context'] = ctx
                        init_log.save(update_fields=['details'])
                    report.save(update_fields=['amount_lost', 'updated_at'])
                    updated = True
            except Exception as e:
                messages.error(request, f"Invalid amount provided: {e}")
                return redirect('reports:detail', reference_number=reference_number)

        if evidence_file:
            try:
                validate_file_upload(evidence_file)
                storage = get_storage_service()
                meta = storage.upload_evidence(evidence_file)
                ReportEvidence.objects.create(
                    report=report,
                    file=evidence_file,
                    file_type=evidence_type,
                    description=evidence_desc or 'Bank Transaction Receipt',
                    is_confidential=False,
                    storage_provider=meta.get('storage_provider', 'local'),
                    storage_public_id=meta.get('storage_public_id', ''),
                    storage_resource_type=meta.get('storage_resource_type', 'image'),
                    storage_format=meta.get('storage_format', ''),
                )
                updated = True
            except Exception as e:
                messages.error(request, f"Evidence upload failed: {e}")
                return redirect('reports:detail', reference_number=reference_number)

        if updated:
            messages.success(request, "Your case evidence and financial claim have been updated. You can now proceed to generate the official dossier.")
        return redirect('reports:detail', reference_number=reference_number)


class DossierCheckoutView(LoginRequiredMixin, View):
    """
    Handles payment initiation for the Official Police & Bank Evidence Dossier.
    Supports instant Paystack Pay-As-You-Go checkout and manual direct bank transfer.
    """
    def post(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)
        if report.reporter != request.user and not request.user.is_staff and not is_moderator(request.user):
            raise PermissionDenied("You do not have authorization to request a dossier for this report.")

        if not report.has_evidence_and_amount:
            messages.warning(request, "Please ensure both the financial amount lost and at least one evidence file are provided before generating the dossier.")
            return redirect('reports:detail', reference_number=reference_number)

        from payments.models import SiteSettings
        site_settings = SiteSettings.get()
        dossier_price = site_settings.get_service_price('police_dossier')
        is_free_mode = site_settings.is_service_free('police_dossier') or dossier_price == 0
        payment_method = request.POST.get('payment_method', 'paystack')

        if is_free_mode or payment_method == 'free':
            from reports.services import record_dossier_access
            from reports.models import EvidenceDossier, generate_dossier_tracking_id
            import hashlib
            tracking_id = generate_dossier_tracking_id()
            hash_input = f"{report.reference_number}:{report.incident_date}:{report.amount_lost}:{tracking_id}"
            section84_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()
            dossier = EvidenceDossier.objects.create(
                tracking_id=tracking_id,
                report=report,
                user=request.user,
                amount_paid=0,
                payment_method='admin_waiver',
                payment_status='verified',
                section84_hash=section84_hash,
                issued_at=timezone.now(),
            )
            record_dossier_access(dossier, 'dossier_order', request, user=request.user)
            messages.success(request, "Official Police & Bank Evidence Dossier has been unlocked and is ready to print.")
            return redirect('reports:detail', reference_number=reference_number)

        elif payment_method == 'subscription':
            from payments.services import check_user_entitlement, consume_user_entitlement, get_active_subscription
            from reports.services import record_dossier_access
            from reports.models import EvidenceDossier, generate_dossier_tracking_id
            import hashlib

            allowed, ent_reason, ent_details = check_user_entitlement(request.user, service='police_dossier', cost=1)
            active_sub = get_active_subscription(request.user)
            if not allowed and not active_sub:
                messages.error(request, "Your active subscription quota does not cover this service or has expired.")
                return redirect('reports:detail', reference_number=reference_number)

            consume_user_entitlement(request.user, service='police_dossier', cost=1)

            tracking_id = generate_dossier_tracking_id()
            hash_input = f"{report.reference_number}:{report.incident_date}:{report.amount_lost}:{tracking_id}"
            section84_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()
            plan_name = active_sub.plan.name if (active_sub and active_sub.plan) else "Subscription Plan"

            dossier, _ = EvidenceDossier.objects.update_or_create(
                report=report,
                defaults={
                    'tracking_id': tracking_id,
                    'user': request.user,
                    'amount_paid': 0,
                    'payment_method': 'subscription',
                    'payment_status': 'verified',
                    'section84_hash': section84_hash,
                    'issued_at': timezone.now(),
                }
            )

            # Record internal transaction in ledger for audit trail
            from payments.models import Transaction
            Transaction.objects.create(
                user=request.user,
                reference=f"VNG-SUB-DOS-{tracking_id}",
                amount_kobo=0,
                status='success',
                is_active=False,
                plan=active_sub.plan if active_sub else None,
                paystack_response={
                    'data': {
                        'metadata': {
                            'service': 'police_dossier',
                            'report_ref': report.reference_number,
                            'tracking_id': tracking_id,
                            'plan_name': plan_name,
                            'method': 'subscription_package',
                        }
                    }
                }
            )

            record_dossier_access(dossier, 'dossier_order', request, user=request.user)
            messages.success(request, f"Official Police & Bank Evidence Dossier unlocked successfully via your {plan_name} subscription package.")
            return redirect('reports:detail', reference_number=reference_number)

        if payment_method == 'manual_transfer':
            manual_ref = request.POST.get('manual_transfer_ref', '').strip()
            manual_receipt = request.FILES.get('manual_receipt')

            if not manual_ref and not manual_receipt:
                messages.error(request, "Please provide your bank transfer session ID / sender name or upload your payment receipt.")
                return redirect('reports:detail', reference_number=reference_number)

            from reports.models import EvidenceDossier
            dossier, created = EvidenceDossier.objects.get_or_create(
                report=report,
                user=request.user,
                payment_status='pending',
                defaults={
                    'amount_paid': dossier_price,
                    'payment_method': 'manual_transfer',
                    'manual_transfer_ref': manual_ref,
                    'manual_receipt': manual_receipt,
                }
            )
            if not created:
                dossier.manual_transfer_ref = manual_ref
                if manual_receipt:
                    dossier.manual_receipt = manual_receipt
                dossier.amount_paid = dossier_price
                dossier.payment_method = 'manual_transfer'
                dossier.save()

            AuditLog.objects.create(
                report=report,
                action="DOSSIER_MANUAL_PAYMENT_SUBMITTED",
                performed_by=request.user,
                ip_address=get_client_ip(request),
                details={
                    "tracking_id": dossier.tracking_id,
                    "manual_ref": manual_ref,
                    "amount_naira": dossier_price,
                }
            )
            messages.success(
                request,
                f"Your payment proof of ₦{dossier_price:,.0f} has been submitted. Our compliance team will review and unlock your official dossier shortly."
            )
            return redirect('reports:detail', reference_number=reference_number)

        elif payment_method == 'flutterwave':
            try:
                from django.urls import reverse
                from payments.flutterwave_services import initialize_flutterwave_service_checkout
                from reports.models import EvidenceDossier, generate_dossier_tracking_id
                tracking_id = generate_dossier_tracking_id()
                EvidenceDossier.objects.create(
                    tracking_id=tracking_id,
                    report=report,
                    user=request.user,
                    amount_paid=dossier_price,
                    payment_method='flutterwave',
                    payment_status='pending',
                )
                res = initialize_flutterwave_service_checkout(
                    request.user,
                    'police_dossier',
                    dossier_price,
                    callback_url=request.build_absolute_uri(reverse('payments:flutterwave_callback')),
                    metadata={
                        'service': 'police_dossier',
                        'report_ref': report.reference_number,
                        'tracking_id': tracking_id,
                    },
                )
                return redirect(res['authorization_url'])
            except Exception as e:
                logger.error("Failed to initialize dossier Flutterwave checkout for %s: %s", reference_number, e)
                messages.error(request, f"Unable to initialize payment: {e}")
                return redirect('reports:detail', reference_number=reference_number)

        else:
            try:
                from django.urls import reverse
                from payments.services import initialize_service_checkout
                from reports.models import EvidenceDossier, generate_dossier_tracking_id
                tracking_id = generate_dossier_tracking_id()
                EvidenceDossier.objects.create(
                    tracking_id=tracking_id,
                    report=report,
                    user=request.user,
                    amount_paid=dossier_price,
                    payment_method='paystack',
                    payment_status='pending',
                )
                checkout_data = initialize_service_checkout(
                    user=request.user,
                    service='police_dossier',
                    tier='standard',
                    amount_naira=dossier_price,
                    callback_url=request.build_absolute_uri(reverse('payments:callback')),
                    metadata={
                        'service': 'police_dossier',
                        'report_ref': report.reference_number,
                        'tracking_id': tracking_id,
                    }
                )
                request.session['vng_pending_ref'] = checkout_data['reference']
                return redirect(checkout_data['authorization_url'])
            except Exception as e:
                logger.error("Failed to initialize dossier Paystack checkout for %s: %s", reference_number, e)
                messages.error(request, f"Unable to initialize payment: {e}")
                return redirect('reports:detail', reference_number=reference_number)


class DossierDownloadView(View):
    """
    Renders the formal, court- and police-ready Evidence Dossier
    certified under Section 84 of the Nigerian Evidence Act 2011.
    """
    def get(self, request, reference_number):
        report = get_object_or_404(FraudReport, reference_number=reference_number)
        is_owner = (request.user.is_authenticated and report.reporter == request.user)
        is_staff_user = (request.user.is_authenticated and (request.user.is_staff or is_moderator(request.user)))

        dossier = report.dossiers.filter(payment_status='verified').first()
        if not dossier:
            if is_staff_user:
                from reports.models import EvidenceDossier
                dossier = EvidenceDossier(
                    tracking_id=f"PREVIEW-{report.reference_number}",
                    report=report,
                    user=request.user,
                    amount_paid=0,
                    payment_method='admin_waiver',
                    payment_status='verified',
                    issued_at=timezone.now(),
                )
            else:
                messages.warning(request, "An official dossier has not been unlocked for this report. Please complete payment to download.")
                return redirect('reports:detail', reference_number=reference_number)

        import hashlib
        hash_input = f"{report.reference_number}:{report.incident_date}:{report.amount_lost}:{dossier.tracking_id}"
        section84_hash = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()
        if not dossier.section84_hash and dossier.pk:
            dossier.section84_hash = section84_hash
            dossier.save(update_fields=['section84_hash'])

        if dossier.pk:
            from reports.services import record_dossier_access
            record_dossier_access(dossier, 'pdf_download', request, user=request.user)

        from core.models import SiteConfiguration
        site_config = SiteConfiguration.get_solo()

        # Dynamic Section 84 QR verification generation
        qr_code_data_uri = None
        qr_verify_url = ""
        try:
            from django.conf import settings
            from django.urls import reverse
            import qrcode
            import io
            import base64
            qr_verify_url = request.build_absolute_uri(
                reverse('reports:dossier_verify_public', args=[dossier.tracking_id])
            )
            # If in production and base_url is configured, prioritize site canonical domain
            if not getattr(settings, 'DEBUG', False) and getattr(site_config, 'base_url', ''):
                rel_path = reverse('reports:dossier_verify_public', args=[dossier.tracking_id])
                qr_verify_url = f"{site_config.base_url.rstrip('/')}{rel_path}"
            # In local development mode, dynamically resolve the currently active Wi-Fi, LAN, or
            # mobile hotspot IP on each request so QR codes adapt automatically whenever you change networks.
            elif getattr(settings, 'DEBUG', False) or '127.0.0.1' in qr_verify_url or 'localhost' in qr_verify_url:
                lan_ip = None
                try:
                    import socket
                    # Primary check: ask OS network stack for currently active outgoing LAN interface
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    s.settimeout(0.3)
                    s.connect(('8.8.8.8', 80))
                    lan_ip = s.getsockname()[0]
                    s.close()
                except Exception:
                    pass

                # Fallback: inspect network interfaces on host (e.g. mobile hotspot or offline router)
                if not lan_ip or lan_ip.startswith('127.'):
                    try:
                        import socket
                        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
                            if not ip.startswith('127.') and not ip.startswith('169.254.'):
                                lan_ip = ip
                                break
                    except Exception:
                        pass

                if lan_ip and not lan_ip.startswith('127.'):
                    qr_verify_url = qr_verify_url.replace('127.0.0.1', lan_ip).replace('localhost', lan_ip)
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=6,
                border=1,
            )
            qr.add_data(qr_verify_url)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="#0F172A", back_color="white")
            buffer = io.BytesIO()
            qr_img.save(buffer, format="PNG")
            qr_code_data_uri = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode('utf-8')}"
        except Exception as qr_err:
            logger.warning("Failed to generate dossier QR code for %s: %s", getattr(dossier, 'tracking_id', 'unknown'), qr_err)

        context = {
            'report': report,
            'dossier': dossier,
            'site_config': site_config,
            'exhibits': report.evidence_files.all(),
            'section84_hash': section84_hash,
            'suspect_context': report.suspect_context,
            'issued_date': dossier.issued_at or timezone.now(),
            'qr_code_data_uri': qr_code_data_uri,
            'qr_verify_url': qr_verify_url,
        }
        return render(request, 'reports/dossier_print.html', context)


class DossierVerifyPublicView(View):
    """
    Public digital verification endpoint scanned from the QR code on the printed dossier,
    or accessed directly by officers/citizens searching by Tracking ID or Report Reference.
    """
    def get(self, request, tracking_id=None):
        from reports.models import EvidenceDossier
        from core.models import SiteConfiguration
        from reports.services import record_dossier_access

        site_config = SiteConfiguration.get_solo()
        raw_query = request.GET.get('q') or request.GET.get('tracking_id')

        # If user searched via GET parameter, resolve or redirect
        if not tracking_id and raw_query:
            query = raw_query.strip()
            dossier = (
                EvidenceDossier.objects.filter(tracking_id__iexact=query).first()
                or EvidenceDossier.objects.filter(report__reference_number__iexact=query, payment_status='verified').first()
            )
            if dossier:
                return redirect('reports:dossier_verify_public', tracking_id=dossier.tracking_id)
            return render(request, 'reports/dossier_verify_search.html', {
                'site_config': site_config,
                'searched_query': query,
                'not_found': True,
            })

        # If no tracking_id was supplied in the URL and no search was performed, show search portal
        if not tracking_id:
            return render(request, 'reports/dossier_verify_search.html', {
                'site_config': site_config,
            })

        # Find dossier by tracking ID (case-insensitive) or by parent report reference
        dossier = (
            EvidenceDossier.objects.filter(tracking_id__iexact=tracking_id).first()
            or EvidenceDossier.objects.filter(report__reference_number__iexact=tracking_id, payment_status='verified').first()
        )
        if not dossier:
            return render(request, 'reports/dossier_verify_search.html', {
                'site_config': site_config,
                'searched_query': tracking_id,
                'not_found': True,
            })

        # Telemetry & Audit log on every QR scan
        scan_log = record_dossier_access(dossier, 'qr_scan', request, user=request.user if request.user.is_authenticated else None)

        context = {
            'dossier': dossier,
            'report': dossier.report,
            'site_config': site_config,
            'is_valid': dossier.payment_status == 'verified',
            'scan_count': dossier.scan_count,
            'last_scanned_at': dossier.last_scanned_at,
            'scan_telemetry': scan_log,
            'exhibits': dossier.report.evidence_files.all(),
        }
        return render(request, 'reports/dossier_verify_public.html', context)
