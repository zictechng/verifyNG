from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.shortcuts import redirect
from django.views.generic import TemplateView

from reports.models import FraudReport, Dispute
from verification.models import VerificationRequest
from core.permissions import is_moderator, is_verification_officer, is_employer
from verification.models import VerificationRequest, VerificationCertificate

# ── Add to top imports ────────────────────────────────────────────────────────
import hashlib
from django.views.generic import FormView
from django import forms as django_forms

from employer.models import StaffCheckRequest, EmployerProfile


# ─── Reusable helpers ────────────────────────────────────────────────────────

def _paginate(request, queryset, per_page=10, param="page"):
    """
    Reusable pagination helper.
    Returns a Page object for the given queryset.
    Uses distinct query-param names so multiple paginators on one page don't
    interfere: pass param='rpage' for reports, param='vpage' for verifications, etc.
    """
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get(param, 1)
    try:
        return paginator.page(page_number)
    except PageNotAnInteger:
        return paginator.page(1)
    except EmptyPage:
        return paginator.page(paginator.num_pages)


def _get_staff_context(user):
    """
    Returns moderator / officer queue counters for privileged users.
    Isolated so the logic is reusable across any view that needs it
    (dashboard, admin portal, etc.) without duplicating queries.
    """
    ctx = {
        "is_moderator": is_moderator(user),
        "is_officer": is_verification_officer(user) or user.is_superuser,
        "pending_moderation_count": 0,
        "open_disputes_count": 0,
        "pending_verification_count": 0,
    }
    if ctx["is_moderator"]:
        ctx["pending_moderation_count"] = FraudReport.objects.filter(
            state__in=["submitted", "under_review"]
        ).count()
        ctx["open_disputes_count"] = Dispute.objects.filter(
            status__in=["opened", "under_review"]
        ).count()
    if ctx["is_officer"]:
        ctx["pending_verification_count"] = VerificationRequest.objects.filter(
            status__in=["pending", "in_progress"]
        ).count()
    return ctx


def _get_user_summary_counts(user):
    """
    Returns summary stat counts for the dashboard stat strip.
    Kept separate so the numbers can be reused in a future API or widget
    without re-fetching the full queryset.
    """
    return {
        "total_reports": FraudReport.objects.filter(reporter=user).count(),
        "total_verifications": VerificationRequest.objects.filter(requester=user).count(),
        "total_disputes": Dispute.objects.filter(disputant=user).count(),
        "completed_verifications": VerificationRequest.objects.filter(
            requester=user, status="completed"
        ).count(),
    }


# ─── Views ───────────────────────────────────────────────────────────────────

class DashboardIndexView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            from core.permissions import is_admin_or_subadmin, is_employer
            if is_admin_or_subadmin(request.user):
                return redirect('admin_portal:overview')
            if is_employer(request.user):
                return redirect('employer:dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        # Paginated querysets — each uses its own page param
        reports_qs = (
            FraudReport.objects.filter(reporter=user)
            .select_related("target_subject")
            .order_by("-created_at")
        )
        verifications_qs = (
            VerificationRequest.objects.filter(requester=user)
            .select_related("target_subject")
            .prefetch_related("result")
            .order_by("-created_at")
        )
        disputes_qs = (
            Dispute.objects.filter(disputant=user)
            .select_related("report", "report__target_subject")
            .order_by("-created_at")
        )

        ctx["user_reports"] = _paginate(self.request, reports_qs, per_page=10, param="rpage")
        ctx["user_verifications"] = _paginate(self.request, verifications_qs, per_page=10, param="vpage")
        ctx["user_disputes"] = _paginate(self.request, disputes_qs, per_page=5, param="dpage")
        
        # User's certificates (most recent 5 for dashboard preview)
        user_certs_qs = (
            VerificationCertificate.objects
            .filter(holder=user, is_active=True)
            .select_related('subject')
            .order_by('-created_at')
        )
        ctx['user_certificates'] = user_certs_qs[:5]
        all_user_certs = list(user_certs_qs)
        ctx['has_active_monitoring'] = any(c.status == 'active' and c.is_monitoring_valid for c in all_user_certs)
        ctx['can_join_update_service'] = any(c.status == 'active' and c.in_grace_period and not c.is_monitoring_valid for c in all_user_certs)

        # Pre-paid unconsumed credits auto-detection (dismissible on dashboard)
        if self.request.GET.get('dismiss_prepaid'):
            self.request.session['dismissed_prepaid_banner'] = True

        from payments.models import Transaction
        unconsumed_orders = []
        is_dismissed = self.request.session.get('dismissed_prepaid_banner', False)
        if not is_dismissed:
            for tx in Transaction.objects.filter(user=user, status='success', is_active=True).order_by('-created_at'):
                meta = (tx.paystack_response or {}).get('data', {}).get('metadata', {})
                serv = meta.get('service') or ''
                tier = meta.get('tier') or ''
                if serv in ('verification', 'business_verification'):
                    unconsumed_orders.append({
                        'title': 'Identity & Due Diligence Verification',
                        'reference': tx.reference,
                        'amount_naira': tx.amount_naira,
                        'action_url': f"/verification/new/?paid_ref={tx.reference}&type={tier}",
                        'service': serv,
                        'created_at': tx.created_at,
                    })
                elif serv in ('certificate', 'certificate_apply'):
                    unconsumed_orders.append({
                        'title': 'TrustPass Background Clearance Certificate',
                        'reference': tx.reference,
                        'amount_naira': tx.amount_naira,
                        'action_url': f"/verification/certificate/apply/?paid_ref={tx.reference}&level={tier}",
                        'service': serv,
                        'created_at': tx.created_at,
                    })
                elif serv == 'public_check':
                    unconsumed_orders.append({
                        'title': 'Public Record Lookup',
                        'reference': tx.reference,
                        'amount_naira': tx.amount_naira,
                        'action_url': f"/check/?paid_ref={tx.reference}",
                        'service': serv,
                        'created_at': tx.created_at,
                    })
        ctx['unconsumed_orders'] = unconsumed_orders

        # Summary stat strip
        ctx.update(_get_user_summary_counts(user))

        # Staff/officer context
        ctx.update(_get_staff_context(user))

        # Merchant Trust Seal Self-Service Hub Context
        try:
            from payments.models import MerchantProfile, SiteSettings
            from payments.merchant_views import get_merchant_fraud_reports
            from core.email_utils import get_dynamic_base_url
            site_settings = SiteSettings.get()
            merchant = MerchantProfile.objects.filter(user=user).first()
            if merchant:
                ctx['dashboard_merchant'] = merchant
                ctx['merchant_is_free'] = site_settings.is_service_free('merchant_badge')
                ctx['merchant_price'] = site_settings.get_service_price('merchant_badge')

                # Active Customer Disputes against this merchant's store
                merchant_disputes_qs = get_merchant_fraud_reports(merchant)
                ctx['merchant_active_disputes_count'] = merchant_disputes_qs.count()
                ctx['merchant_has_disputes'] = merchant_disputes_qs.exists()

                # Public bio link & embed snippet tag
                try:
                    site_base = self.request.build_absolute_uri('/')[:-1]
                except Exception:
                    site_base = get_dynamic_base_url()

                ctx['merchant_public_url'] = f"{site_base}/trust-seal/v/{merchant.store_slug}/"
                ctx['merchant_embed_script'] = f'<script src="{site_base}/static/js/verifyng-badge.js" data-merchant="{merchant.store_slug}"></script>'

                if merchant.trial_ends_at:
                    now = timezone.now()
                    delta = merchant.trial_ends_at - now
                    days_remaining = max(0, delta.days)
                    ctx['merchant_trial_days_remaining'] = days_remaining
                    ctx['merchant_trial_is_expiring'] = (days_remaining <= 7)
                    ctx['merchant_trial_expired'] = (delta.total_seconds() <= 0)
        except Exception:
            pass

        return ctx


class WhoCheckedMeForm(django_forms.Form):
    nin = django_forms.CharField(
        label='Your National ID / NIN',
        max_length=25,
        min_length=6,
        widget=django_forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. 12345678901 or GHA-123456789-0',
            'autocomplete': 'off',
        }),
        error_messages={
            'required': 'Please enter your National ID / NIN.',
            'min_length': 'National ID / NIN must be at least 6 characters.',
            'max_length': 'National ID / NIN must be at most 25 characters.',
        }
    )

    def clean_nin(self):
        nin = self.cleaned_data['nin'].strip()
        cleaned = re.sub(r'[\s\-]', '', nin)
        if not (6 <= len(cleaned) <= 25 and cleaned.isalnum()):
            raise django_forms.ValidationError('National ID / NIN must be 6 to 25 alphanumeric characters.')
        return nin


class WhoCheckedMeView(LoginRequiredMixin, FormView):
    """
    Lets a worker enter their NIN to see which employers ran a background
    check against them via StaffCheckRequest.
    NIN is hashed server-side; raw NIN is never stored or logged.
    """
    template_name = 'dashboard/who_checked_me.html'
    form_class = WhoCheckedMeForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and is_employer(request.user) and not (request.user.is_staff or request.user.is_superuser):
            return redirect('employer:dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['checked_by'] = None   # results not shown until form submitted
        return ctx

    def form_valid(self, form):
        raw_nin = form.cleaned_data['nin']
        # Hash the NIN exactly as the employer side does
        nin_hash = hashlib.sha256(raw_nin.encode('utf-8')).hexdigest()

        checks = (
            StaffCheckRequest.objects
            .filter(nin_hash=nin_hash, is_active=True)
            .select_related('employer')
            .order_by('-created_at')
        )

        # Build a privacy-safe result set — omit result_data / result_summary
        results = [
            {
                'company_name': c.employer.company_name,
                'industry':     c.employer.industry,
                'check_type':   c.get_check_type_display(),
                'purpose':      c.purpose or '—',
                'date':         c.created_at,
                'status':       c.get_status_display(),
            }
            for c in checks
        ]

        return self.render_to_response(self.get_context_data(
            form=form,
            checked_by=results,
            nin_last4=f"****{raw_nin[-4:]}",
        ))



