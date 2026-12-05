
# payments/views.py
import json
import logging
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from core.rate_limiting import get_client_ip
from core.rate_limiting import check_rate_limit

from .models import FreeUsageQuota, Plan, SiteSettings, Subscription, Transaction, PaymentAuditLog
from .services import (
    get_active_subscription,
    get_user_prepaid_balance,
    initialize_transaction,
    process_webhook_event,
    verify_transaction,
    verify_webhook_signature,
)
from .tasks import verify_pending_transaction
from core.rate_limiting import get_client_ip

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public — Plans listing
# ---------------------------------------------------------------------------

def plans_list(request):
    """
    Mobile-first pricing page.
    Loads all active plans + their features.  Admin controls everything.
    """
    site_settings = SiteSettings.get()

    if site_settings.maintenance_mode:
        return render(request, 'payments/maintenance.html')

    plans = (
        Plan.objects.filter(is_active=True)
        .prefetch_related('features')
        .order_by('display_order', 'price_kobo')
    )

    active_subscription = None
    free_quota = None
    user_balance = 0

    if request.user.is_authenticated:
        active_subscription = get_active_subscription(request.user)
        free_quota = FreeUsageQuota.for_user(request.user)
        from .services import get_user_prepaid_balance
        user_balance = get_user_prepaid_balance(request.user)

    context = {
        'plans': plans,
        'active_subscription': active_subscription,
        'free_quota': free_quota,
        'user_balance': user_balance,
        'site_settings': site_settings,
        'page_title': 'Plans & Pricing',
    }
    return render(request, 'payments/plans.html', context)


@login_required
def dismiss_prepaid_banner(request):
    """Marks the dashboard pre-paid reminder banner as dismissed in user session."""
    request.session['dismissed_prepaid_banner'] = True
    request.session['dismissed_employer_prepaid_banner'] = True
    from django.http import JsonResponse
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        return JsonResponse({'ok': True})
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(next_url)


# ---------------------------------------------------------------------------
# Authenticated — Checkout Review & Confirmation
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Authenticated — Service-Level Pay-As-You-Go Review & Execution
# ---------------------------------------------------------------------------

@login_required
def service_checkout_review(request, service_key):
    """
    Displays an Order Review & Confirmation screen for any Pay-As-You-Go service
    before redirecting off-site to Paystack.
    """
    site_settings = SiteSettings.get()
    tier = request.GET.get('tier', 'standard')

    service_catalog = {
        'public_check': {
            'name': 'Public Trust & Safety Search / Record Lookup',
            'badge': 'Single Record Search',
            'description': 'Real-time cryptographic database check for Phone Numbers, NIN, Bank Accounts, or CAC Registration numbers.',
            'coverage': 'Instant Search Result & Alert History',
            'price': site_settings.price_public_check,
            'tier': 'standard',
        },
        'person_check': {
            'name': 'Person Quick-Check / Tenant Screening',
            'badge': 'Single Person Query',
            'description': 'Instant phone / NIN reputation check, fraud allegations history, and trust clearance query.',
            'coverage': 'Instant Reputation & Alert Summary',
            'price': site_settings.price_person_check,
            'tier': 'standard',
        },
        'certificate_verify': {
            'name': 'Workforce Certificate Status Verification',
            'badge': 'Single Credential Check',
            'description': 'Employer 3-point credential validity confirmation and revocation check.',
            'coverage': 'Instant Verification Verdict',
            'price': site_settings.price_certificate_verify,
            'tier': 'standard',
        },
        'staff_check': {
            'name': 'Staff Background Investigation (Enhanced)' if tier == 'enhanced' else 'Staff Background Investigation (Standard)',
            'badge': 'Executive Due Diligence' if tier == 'enhanced' else 'Standard Pre-Employment Check',
            'description': 'Comprehensive executive screening including multi-registry check and physical vetting.' if tier == 'enhanced' else 'Standard single staff check verifying NIN, phone, adverse employment history, and fraud alerts.',
            'coverage': 'Official Officer Review & Downloadable Summary',
            'price': site_settings.price_staff_check_enhanced if tier == 'enhanced' else site_settings.price_staff_check_standard,
            'tier': tier,
        },
        'certificate': {
            'name': 'TrustPass Clearance Certificate (Enhanced - 3 Years)' if tier == 'enhanced' else 'TrustPass Clearance Certificate (Standard - 1 Year)',
            'badge': '3-Year Management Credential' if tier == 'enhanced' else '1-Year Workplace Credential',
            'description': 'Multi-identifier integrity clearance certificate with continuous monitoring eligibility.' if tier == 'enhanced' else 'Official candidate workplace integrity credential with tamper-evident QR verification code.',
            'coverage': 'Tamper-Evident Digital Certificate + PDF',
            'price': site_settings.price_trustpass_3yr if tier == 'enhanced' else site_settings.price_trustpass_1yr,
            'tier': tier,
        },
        'verification': {
            'name': (
                'Full Comprehensive Due Diligence (Property, Land & Vehicles)' if tier == 'full_check'
                else ('Corporate & CAC Business Due Diligence' if tier == 'business'
                else 'Document & Identity Verification (Basic)')
            ),
            'badge': (
                'Fieldwork & Multi-Registry Vetting' if tier == 'full_check'
                else ('CAC Company Investigation' if tier == 'business'
                else 'Identity & Address Document Diligence')
            ),
            'description': (
                'Officer search at Lands Bureau for C of O / Deeds, customs clearance status for vehicle VINs, or commercial contract vetting.' if tier == 'full_check'
                else ('Official CAC registry inspection for status report, listed directors, registered office, and active standing.' if tier == 'business'
                else 'Primary-source verification of government identity documents or utility address proof.')
            ),
            'coverage': 'Official Tamper-Evident Verification Report Issued by Officers',
            'price': site_settings.price_verification_business if tier in ('business', 'full_check') else site_settings.price_verification_basic,
            'tier': tier,
        },
        'monitoring': {
            'name': 'Certificate Monitoring Services (TrustPass)',
            'badge': '365-Day Active Verification Standing',
            'description': (
                'Continuous workforce trust assurance: real-time validation and active standing for your employed personnel.'
                if (request.user.is_authenticated and getattr(request.user, 'is_employer', False))
                else 'Enables employers and landlords to easily verify your active certificate and build trust, without paying for repeat checks each time you prove your integrity for jobs or tenancy.'
            ),
            'coverage': '1-Year Active Verification Standing',
            'price': site_settings.price_monitoring_annual,
            'tier': 'annual',
        },
        'bulk_upload': {
            'name': 'Bulk Candidate Screening (CSV Upload)',
            'badge': 'Per-Candidate Batch Screening',
            'description': 'Upload a CSV of candidates for batch background verification, NIN checks, and fraud alert screening.',
            'coverage': 'Bulk Verification Report per Uploaded Candidate',
            'price': site_settings.price_bulk_check_per_row,
            'tier': 'standard',
        },
        'merchant_badge': {
            'name': 'Verified Merchant Trust Seal Monthly Subscription',
            'badge': 'Verified Seller Seal',
            'description': 'Monthly renewal for your official verified merchant bio badge, website widget, and public reassurance dossier.',
            'coverage': 'Live Verified Seal + Anti-Clone Bio Link + 24/7 Monitoring',
            'price': getattr(site_settings, 'price_merchant_badge_monthly', 2500),
            'tier': 'standard',
        },
    }

    item = service_catalog.get(service_key)
    if not item:
        messages.error(request, _("Selected service is not recognized."))
        return redirect('payments:plans')

    from django.utils.translation import get_language
    from .models import _auto_translate_text
    active_lang = get_language() or ''
    if active_lang and not active_lang.startswith('en'):
        item = {
            **item,
            'name': _auto_translate_text(item['name'], active_lang),
            'badge': _auto_translate_text(item['badge'], active_lang),
            'description': _auto_translate_text(item['description'], active_lang),
            'coverage': _auto_translate_text(item['coverage'], active_lang),
        }

    if service_key == 'monitoring' and request.user.is_authenticated and not (request.user.is_staff or request.user.is_superuser):
        from core.permissions import is_employer
        if is_employer(request.user):
            messages.info(request, "Employers verify candidate certificates via the Verify Certificate tool. The Continuous Update Service is managed directly by the individual certificate holder.")
            return redirect('employer:certificate_verify')

    if request.method == 'POST' and request.POST.get('payment_method') == 'manual_transfer':
        manual_ref = (request.POST.get('manual_transfer_ref') or '').strip()
        manual_receipt = request.FILES.get('manual_receipt')
        if not manual_ref and not manual_receipt:
            messages.error(request, _("Please enter your sender name/reference or upload a transfer receipt screenshot."))
        else:
            receipt_url = ''
            if manual_receipt:
                from django.core.files.storage import default_storage
                saved_path = default_storage.save(
                    f"manual_receipts/{uuid.uuid4().hex[:10]}_{manual_receipt.name}",
                    manual_receipt,
                )
                receipt_url = default_storage.url(saved_path)

            manual_txn_ref = f"MANUAL-SVC-{uuid.uuid4().hex[:12].upper()}"
            txn = Transaction.objects.create(
                user=request.user,
                reference=manual_txn_ref,
                paystack_reference=manual_txn_ref,
                amount_kobo=int(item['price']) * 100,
                currency='NGN',
                status='pending',
                paystack_response={
                    'manual_transfer': True,
                    'service_key': service_key,
                    'tier': tier,
                    'manual_transfer_ref': manual_ref,
                    'receipt_uploaded': bool(manual_receipt),
                    'receipt_url': receipt_url,
                    'lang': getattr(request, 'LANGUAGE_CODE', 'en'),
                },
            )
            request.session['manual_transfer_submitted'] = {
                'order_name': item['name'],
                'amount_naira': int(item['price']),
                'reference': manual_ref or txn.paystack_reference,
            }
            return redirect('payments:manual_transfer_submitted')

    return render(request, 'payments/service_checkout_review.html', {
        'service_key': service_key,
        'item': item,
        'tier': tier,
        'site_settings': site_settings,
        'page_title': f'Review Order: {item["name"]}',
    })


@login_required
def payment_success(request):
    data = request.session.get('payment_success')
    if not data:
        return redirect('dashboard:index')
    return render(request, 'payments/payment_success.html', {
        'order_name': data.get('order_name', ''),
        'amount_naira': data.get('amount_naira', 0),
        'reference': data.get('reference', ''),
        'site_settings': SiteSettings.get(),
    })


@login_required
def manual_transfer_submitted(request):
    data = request.session.get('manual_transfer_submitted')
    if not data:
        return redirect('payments:plans')
    return render(request, 'payments/manual_transfer_submitted.html', {
        'order_name': data.get('order_name', ''),
        'amount_naira': data.get('amount_naira', 0),
        'reference': data.get('reference', ''),
        'site_settings': SiteSettings.get(),
    })


@login_required
def service_checkout_execute(request, service_key):
    """
    Initiates Paystack checkout for a Pay-As-You-Go single service order
    and redirects the customer to Paystack.
    """
    tier = request.GET.get('tier') or request.POST.get('tier') or 'standard'
    site_settings = SiteSettings.get()
    if site_settings.maintenance_mode:
        messages.error(request, "Payments are temporarily unavailable. Please try again later.")
        return redirect('payments:plans')

    amount = site_settings.get_service_price(service_key, tier)
    if not amount or amount <= 0:
        messages.error(request, "Invalid service pricing.")
        return redirect('payments:plans')

    if service_key == 'monitoring' and not (request.user.is_staff or request.user.is_superuser):
        from core.permissions import is_employer
        if is_employer(request.user):
            messages.info(request, "Employers verify candidate certificates via the Verify Certificate tool. The Continuous Update Service is managed directly by the individual certificate holder.")
            return redirect('employer:certificate_verify')

    from payments.services import initialize_service_checkout
    try:
        from django.urls import reverse
        checkout_data = initialize_service_checkout(
            user=request.user,
            service=service_key,
            tier=tier,
            amount_naira=amount,
            callback_url=request.build_absolute_uri(reverse('payments:callback')),
            metadata={
                'service': service_key,
                'tier': tier,
            }
        )
        request.session['vng_pending_ref'] = checkout_data['reference']
        return redirect(checkout_data['authorization_url'])
    except Exception as exc:
        logger.exception("Failed to initialize service checkout for %s: %s", service_key, exc)
        messages.error(request, "We could not connect to Paystack payment gateway. Please try again.")
        return redirect('payments:plans')

@login_required
def checkout_review(request, plan_slug):
    """
    Renders an Order Summary & Confirmation screen for the selected plan,
    supporting both Paystack Instant Checkout and Direct Bank Transfer (Manual).
    """
    plan = get_object_or_404(Plan, slug=plan_slug, is_active=True)
    existing = get_active_subscription(request.user)
    if existing and existing.plan_id == plan.id:
        messages.info(request, f"You already have an active {plan.name} subscription.")
        return redirect('payments:my_subscription')

    site_settings = SiteSettings.get()
    from core.models import SiteConfiguration
    site_config = SiteConfiguration.get_solo()

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method', '').strip()

        # Handle free plans directly
        if plan.is_free:
            _activate_free_plan(request.user, plan)
            messages.success(request, f"You're now on the {plan.name} plan!")
            return redirect('payments:my_subscription')

        if payment_method == 'manual_transfer':
            manual_transfer_ref = request.POST.get('manual_transfer_ref', '').strip()
            manual_receipt = request.FILES.get('manual_receipt')

            if not manual_transfer_ref and not manual_receipt:
                messages.error(request, "Please enter your sender name/reference or upload a transfer receipt screenshot.")
                return redirect('payments:checkout_review', plan_slug=plan.slug)

            # Create a new pending subscription record for each payment submission
            sub = Subscription(user=request.user, plan=plan)

            sub.plan = plan
            sub.status = 'pending'
            sub.payment_method = 'manual_transfer'
            sub.manual_transfer_ref = manual_transfer_ref
            if manual_receipt:
                sub.manual_receipt = manual_receipt
            sub.is_active = False
            checkout_lang = getattr(request, 'LANGUAGE_CODE', 'en')
            sub.admin_notes = f"[lang:{checkout_lang}]"
            sub.save()

            # Record pending ledger transaction
            ref = f"VNG-SUB-MAN-{uuid.uuid4().hex[:8].upper()}"
            Transaction.objects.create(
                user=request.user,
                plan=plan,
                subscription=sub,
                reference=ref,
                amount_kobo=plan.price_kobo,
                status='pending',
                is_active=False,
                paystack_response={
                    'receipt_url': sub.manual_receipt.url if sub.manual_receipt else '',
                    'manual_transfer_ref': manual_transfer_ref,
                    'lang': checkout_lang,
                    'data': {
                        'metadata': {
                            'service': 'subscription_plan',
                            'plan_slug': plan.slug,
                            'plan_name': plan.name,
                            'method': 'manual_transfer',
                            'sender_reference': manual_transfer_ref,
                        }
                    }
                }
            )

            request.session['manual_transfer_submitted'] = {
                'order_name': plan.localized_name,
                'amount_naira': int(plan.price_naira),
                'reference': sub.manual_transfer_ref or '',
            }
            return redirect('payments:manual_transfer_submitted')

    pending_sub = Subscription.objects.filter(user=request.user, status='pending', plan=plan).first()

    return render(request, 'payments/checkout_review.html', {
        'plan': plan,
        'site_settings': site_settings,
        'site_config': site_config,
        'pending_sub': pending_sub,
        'page_title': f'Review Order: {plan.name}',
    })


# ---------------------------------------------------------------------------
# Authenticated — Checkout
# ---------------------------------------------------------------------------

@login_required
def checkout(request, plan_slug):
    """
    Initiates a Paystack payment for the chosen plan.
    Free plans are activated directly without a payment redirect.
    """
    # Rate limit: max 10 checkout attempts per hour per IP
    
    is_limited, retry_after = check_rate_limit(request, namespace='payments_checkout', limit=10, window=3600)
    if is_limited:
        messages.error(request, "Too many payment attempts. Please wait before trying again.")
        return redirect('payments:plans')

    site_settings = SiteSettings.get()
    if site_settings.maintenance_mode:
        messages.error(request, "Payments are temporarily unavailable. Please try again later.")
        return redirect('payments:plans')

    plan = get_object_or_404(Plan, slug=plan_slug, is_active=True)

    # Prevent double-paying for the same active plan
    existing = get_active_subscription(request.user)
    if existing and existing.plan_id == plan.id:
        messages.info(request, f"You already have an active {plan.name} subscription.")
        return redirect('payments:my_subscription')

    # Free plan — activate directly, no payment needed
    if plan.is_free:
        _activate_free_plan(request.user, plan)
        messages.success(request, f"You're now on the {plan.name} plan!")
        return redirect('payments:my_subscription')

    try:
        from django.urls import reverse
        result = initialize_transaction(
            request.user,
            plan,
            callback_url=request.build_absolute_uri(reverse('payments:callback')),
        )
    except RuntimeError as exc:
        logger.error("checkout initialize_transaction failed: %s", exc)
        messages.error(request, "We could not connect to the payment gateway. Please try again.")
        return redirect('payments:plans')

    # Store reference in session so callback can verify without a GET param being tampered
    request.session['vng_pending_ref'] = result['reference']
    PaymentAuditLog.objects.create(
        action='CHECKOUT_INITIATED',
        user=request.user,
        ip_address=get_client_ip(request),
        details={'plan_name': plan.name, 'plan_slug': plan.slug, 'reference': result['reference']},
    )

    return redirect(result['authorization_url'])


def _activate_free_plan(user, plan: Plan):
    """Directly activate a free plan for a user."""
    from django.utils import timezone

    # Expire any existing active sub
    Subscription.objects.filter(user=user, status='active').update(
        status='expired', updated_at=timezone.now()
    )
    Subscription.objects.create(
        user=user,
        plan=plan,
        status='active',
        current_period_start=timezone.now(),
        current_period_end=None,  # Free plan — no expiry
    )
    PaymentAuditLog.objects.create(
        action='FREE_PLAN_ACTIVATED',
        user=user,
        details={'plan_name': plan.name, 'plan_id': plan.id},
    )
    logger.info("Free plan activated for user=%s plan=%s", user.username, plan.name)


# ---------------------------------------------------------------------------
# Payment Callback (Paystack redirects user here after payment)
# ---------------------------------------------------------------------------


def _get_service_display_name(service: str, tier: str, amount_naira: float) -> str:
    if service in ('verification', 'business_verification'):
        if tier in ('full_check', 'business', 'business_cac', 'cac', 'corporate', 'property', 'vehicle', 'contract') or amount_naira >= 3500:
            return "Full Comprehensive Due Diligence Verification"
        return "Standard Identity Verification"
    elif service == 'certificate':
        if tier in ('standard', 'comprehensive') or amount_naira >= 3500:
            return "Comprehensive TrustPass Clearance Certificate"
        return "Basic TrustPass Clearance Certificate"
    elif service == 'staff_check':
        if tier == 'comprehensive' or amount_naira >= 2500:
            return "Comprehensive Staff Background Check"
        return "Standard Staff Background Check"
    elif service in ('public_check', 'check'):
        return "Public Record Lookup"
    elif service in ('person_check', 'quick_check'):
        return "Quick Identity Check"
    elif service == 'certificate_verify':
        return "Certificate Status Verification"
    return "Service Verification"


def _route_payg_success(request, transaction):
    meta = (
        transaction.paystack_response.get('data', {}).get('metadata')
        or {}
    )
    service = meta.get('service', '')
    tier = meta.get('tier', 'standard')

    service_title = _get_service_display_name(service, tier, transaction.amount_naira)
    success_msg = (
        f"Payment Successful! Your payment Reference {transaction.reference} "
        f"(₦{transaction.amount_naira:,.0f}) for {service_title} has been confirmed. "
        "You may now proceed with your request."
    )

    if service == 'certificate':
        cert_id = meta.get('certificate_id')
        messages.success(request, success_msg)
        if cert_id:
            return redirect('verification:my_certificate', certificate_id=cert_id)
        return redirect(f"/verification/certificate/apply/?paid_ref={transaction.reference}&level={tier}")

    elif service == 'staff_check':
        check_id = meta.get('staff_check_id')
        messages.success(request, success_msg)
        if check_id:
            return redirect('employer:staff_check_detail', check_id=check_id)
        return redirect(f"/employer/checks/new/?paid_ref={transaction.reference}&tier={tier}")

    elif service in ('verification', 'business_verification'):
        req_ref = meta.get('verification_reference')
        messages.success(request, success_msg)
        if req_ref:
            return redirect('verification:detail', reference_number=req_ref)
        return redirect(f"/verification/new/?paid_ref={transaction.reference}&type={tier}")

    elif service in ('person_check', 'quick_check'):
        from django.urls import reverse
        from core.permissions import is_employer
        query = meta.get('query') or request.session.pop('pending_person_check_query', '')
        messages.success(request, success_msg)
        if is_employer(request.user) or request.user.is_staff or request.user.is_superuser:
            url = reverse('employer:person_check_search')
            if query:
                url += f"?paid_ref={transaction.reference}&query={query}"
        else:
            url = reverse('dashboard:index')
        return redirect(url)

    elif service in ('public_check', 'check'):
        from django.urls import reverse
        id_type = meta.get('identifier_type', '')
        id_val = meta.get('identifier_value', '')
        messages.success(request, success_msg)
        url = reverse('check')
        params = [f"paid_ref={transaction.reference}"]
        if id_type:
            params.append(f"type={id_type}")
        if id_val:
            params.append(f"q={id_val}")
        return redirect(f"{url}?{'&'.join(params)}")

    elif service == 'certificate_verify':
        from django.urls import reverse
        cert_id = meta.get('certificate_id', '')
        surname = meta.get('surname', '')
        dob = meta.get('dob', '')
        messages.success(request, success_msg)
        url = reverse('employer:certificate_verify')
        if cert_id:
            url += f"?paid_ref={transaction.reference}&certificate_id={cert_id}&surname={surname}&date_of_birth={dob}"
        return redirect(url)
    elif service == 'monitoring':
        cert_id = meta.get('certificate_id')
        staff_check_id = meta.get('staff_check_id')
        if cert_id:
            from datetime import timedelta
            from django.utils import timezone
            from verification.models import VerificationCertificate
            from core.audit_utils import log_admin_action
            cert = VerificationCertificate.objects.filter(certificate_id=cert_id, is_active=True).first()
            if cert:
                cert.is_monitoring_active = True
                cert.monitoring_activated_at = timezone.now()
                cert.monitoring_expires_at = timezone.now() + timedelta(days=365)
                update_fields = ['is_monitoring_active', 'monitoring_activated_at', 'monitoring_expires_at', 'updated_at']
                if request.user.is_authenticated and cert.holder != request.user:
                    cert.holder = request.user
                    update_fields.append('holder')
                cert.save(update_fields=update_fields)

                log_admin_action(
                    action='UPDATE_SERVICE_ENROLLED',
                    action_type='VERIFICATION',
                    performed_by=cert.holder or (request.user if request.user.is_authenticated else None),
                    request=request,
                    details={
                        'certificate_id': cert.certificate_id,
                        'transaction_reference': transaction.reference,
                        'amount_naira': float(transaction.amount_naira) if hasattr(transaction, 'amount_naira') else 0,
                        'expires_at': cert.monitoring_expires_at.isoformat(),
                        'phone_number': meta.get('phone', ''),
                        'residential_address': meta.get('address', ''),
                        'email': meta.get('email', ''),
                    }
                )

            transaction.is_active = False
            transaction.save(update_fields=['is_active'])

            request.session['update_service_cert_id'] = cert_id
            messages.success(
                request,
                f"Payment of ₦{transaction.amount_naira:,.0f} verified successfully! "
                "Your certificate is now registered on the Continuous Update Service for 1 year."
            )
            return redirect('verification:update_service_portal')
        elif staff_check_id:
            transaction.is_active = False
            transaction.save(update_fields=['is_active'])
            messages.success(
                request,
                f"Payment of ₦{transaction.amount_naira:,.0f} verified successfully! "
                "Certificate Monitoring Services (TrustPass) is now active."
            )
            return redirect('employer:staff_check_detail', check_id=staff_check_id)
        return redirect('employer:monitoring_list')

    elif service in ('bulk_upload', 'bulk_check'):
        from django.urls import reverse
        from core.permissions import is_employer
        messages.success(request, success_msg)
        if is_employer(request.user):
            return redirect(f"{reverse('employer:bulk_upload_create')}?paid_ref={transaction.reference}")
        else:
            messages.info(
                request,
                "Your bulk screening credit has been loaded. An employer account is required to use the bulk CSV upload feature."
            )
            return redirect('dashboard:index')

    elif service == 'merchant_badge':
        from payments.models import MerchantProfile
        from datetime import timedelta
        merchant = MerchantProfile.objects.filter(user=request.user).first()
        if merchant:
            merchant.status = 'active'
            merchant.trial_ends_at = tz.now() + timedelta(days=30)
            merchant.save()
            messages.success(
                request,
                f"Subscription payment of ₦{transaction.amount_naira:,.0f} confirmed! Your Verified Merchant Seal is active for the next 30 days."
            )
            return redirect('merchant_apply')

    elif service in ('police_dossier', 'dossier', 'evidence_dossier'):
        from django.urls import reverse
        report_ref = meta.get('report_ref')
        if report_ref:
            messages.success(
                request,
                f"Payment of ₦{transaction.amount_naira:,.0f} confirmed! Your Official Police & Bank Evidence Dossier is now unlocked."
            )
            return redirect(reverse('reports:detail', kwargs={'reference_number': report_ref}))

    return None

@login_required
def payment_callback(request):
    """
    Paystack redirects the user here after payment.
    We verify with Paystack's API (never trust the URL params alone).
    """
    # Paystack sends ?reference=xxx or ?trxref=xxx
    reference = request.GET.get('reference') or request.GET.get('trxref', '')
    session_ref = request.session.pop('vng_pending_ref', '')

    # Use session ref as fallback; they must agree if both present
    if not reference:
        reference = session_ref
    elif session_ref and reference != session_ref:
        logger.warning(
            "Callback reference mismatch: GET=%s session=%s user=%s",
            reference, session_ref, request.user.id
        )
        messages.error(request, "Invalid payment reference. Please contact support.")
        return redirect('payments:plans')

    if not reference:
        messages.error(request, "No payment reference found.")
        return redirect('payments:plans')

    # Ensure the transaction belongs to this user
    try:
        transaction = Transaction.objects.select_related('plan').get(reference=reference)
    except Transaction.DoesNotExist:
        messages.error(request, "Transaction not found.")
        return redirect('payments:plans')

    if transaction.user != request.user:
        meta = transaction.paystack_response.get('data', {}).get('metadata', {}) if transaction.paystack_response else {}
        if meta.get('service') == 'monitoring' or meta.get('email') == request.user.email or request.session.get('update_service_cert_id') == meta.get('certificate_id'):
            transaction.user = request.user
            transaction.save(update_fields=['user'])
        else:
            logger.warning(
                "Callback transaction user mismatch: ref=%s tx_user=%s request_user=%s",
                reference, transaction.user_id, request.user.id
            )
            messages.error(request, "Transaction not found.")
            return redirect('payments:plans')

    # If already verified (e.g. webhook beat us here), show result immediately
    if transaction.status == 'success':
        request.session['payment_success'] = {
            'order_name': transaction.plan.localized_name if transaction.plan else ((transaction.paystack_response or {}).get('data', {}).get('metadata', {}).get('service') or 'Service'),
            'amount_naira': int(transaction.amount_naira),
            'reference': transaction.reference or transaction.paystack_reference,
        }
        return redirect('payments:payment_success')

    if transaction.status == 'failed':
        messages.error(
            request,
            f"Payment Unsuccessful: Your payment Reference {transaction.reference} could not be completed. No charge has been made to your account."
        )
        return render(request, 'payments/callback.html', {
            'success': False,
            'transaction': transaction,
            'page_title': 'Payment Failed',
        })

    # Verify with Paystack
    try:
        transaction = verify_transaction(reference)
    except Exception as exc:
        # Fire async retry just in case
        verify_pending_transaction.apply_async(args=[reference], countdown=5)
        logger.error("Callback verify failed (ref=%s): %s", reference, exc)
        messages.warning(
            request,
            "We're confirming your payment in the background. "
            "You'll receive an email once it's confirmed."
        )
        return redirect('payments:my_subscription')

    success = transaction.status == 'success'
    PaymentAuditLog.objects.create(
        action='PAYMENT_SUCCESS' if success else 'PAYMENT_FAILED',
        user=request.user,
        transaction=transaction,
        ip_address=get_client_ip(request),
        details={'reference': reference, 'plan_name': transaction.plan.name if transaction.plan else ''},
    )

    if success:
        request.session['payment_success'] = {
            'order_name': transaction.plan.localized_name if transaction.plan else ((transaction.paystack_response or {}).get('data', {}).get('metadata', {}).get('service') or 'Service'),
            'amount_naira': int(transaction.amount_naira),
            'reference': transaction.reference or transaction.paystack_reference,
        }
        return redirect('payments:payment_success')

    if not success:
        messages.error(
            request,
            f"Payment Unsuccessful: Your payment Reference {transaction.reference} could not be completed. No charge has been made to your account."
        )

    context = {
        'success': success,
        'transaction': transaction,
        'page_title': 'Payment Successful' if success else 'Payment Failed',
    }
    return render(request, 'payments/callback.html', context)


# ---------------------------------------------------------------------------
# Paystack Webhook (server-to-server, CSRF exempt)
# ---------------------------------------------------------------------------

@csrf_exempt
@require_POST
def paystack_webhook(request):
    """
    Receives and processes Paystack webhook events.
    HMAC-SHA512 signature verified before any processing.
    """
    signature = request.headers.get('X-Paystack-Signature', '')
    if not signature:
        return HttpResponse(status=400)

    payload_bytes = request.body
    if not verify_webhook_signature(payload_bytes, signature):
        logger.warning("Paystack webhook: invalid signature")
        return HttpResponse(status=401)

    try:
        event = json.loads(payload_bytes)
    except json.JSONDecodeError:
        return HttpResponse(status=400)

    try:
        process_webhook_event(event)
    except Exception as exc:
        logger.error("Webhook processing error (event=%s): %s", event.get('event'), exc)
        # Return 200 so Paystack doesn't retry endlessly for non-transient errors
        return HttpResponse(status=200)

    return HttpResponse(status=200)


# ---------------------------------------------------------------------------
# Authenticated — My Subscription
# ---------------------------------------------------------------------------

@login_required
def my_subscription(request):
    """Dashboard page showing the user's current subscription, available prepaid balance, and recent transactions."""
    active_sub = get_active_subscription(request.user)
    pending_sub = Subscription.objects.filter(user=request.user, status='pending').select_related('plan').first()
    recent_transactions = (
        Transaction.objects.filter(user=request.user)
        .select_related('plan')
        .order_by('-created_at')[:10]
    )
    free_quota = FreeUsageQuota.for_user(request.user)
    site_settings = SiteSettings.get()
    plans = Plan.objects.filter(is_active=True).order_by('display_order', 'price_kobo')
    user_balance = get_user_prepaid_balance(request.user)

    context = {
        'active_subscription': active_sub,
        'pending_sub': pending_sub,
        'recent_transactions': recent_transactions,
        'free_quota': free_quota,
        'site_settings': site_settings,
        'plans': plans,
        'user_balance': user_balance,
        'page_title': 'My Subscription',
    }
    return render(request, 'payments/my_subscription.html', context)


# ---------------------------------------------------------------------------
# Authenticated — Cancel Subscription
# ---------------------------------------------------------------------------

@login_required
@require_POST
def cancel_subscription(request):
    """
    Cancel the user's active subscription at period end.
    POST-only to prevent CSRF via GET.
    """
    from django.utils import timezone

    active_sub = get_active_subscription(request.user)
    if not active_sub:
        messages.error(request, "You don't have an active subscription to cancel.")
        return redirect('payments:my_subscription')

    active_sub.cancel_at_period_end = True
    active_sub.cancelled_at = timezone.now()
    active_sub.save(update_fields=['cancel_at_period_end', 'cancelled_at', 'updated_at'])
    
    PaymentAuditLog.objects.create(
        action='SUBSCRIPTION_CANCELLED',
        user=request.user,
        subscription=active_sub,
        ip_address=get_client_ip(request),
        details={'plan_name': active_sub.plan.name, 'period_end': str(active_sub.current_period_end)},
    )
    logger.info(
        "Subscription cancel_at_period_end set (user=%s, sub=%s)",
        request.user.username, active_sub.id
    )

    messages.success(
        request,
        f"Your {active_sub.plan.name} subscription will remain active until "
        f"{active_sub.current_period_end.strftime('%d %B %Y') if active_sub.current_period_end else 'the end of your period'}. "
        "It will not renew."
    )
    return redirect('payments:my_subscription')


# ---------------------------------------------------------------------------
# Authenticated — Transaction History
# ---------------------------------------------------------------------------

@login_required
def transaction_history(request):
    """Full paginated transaction history for the authenticated user."""
    from django.core.paginator import Paginator

    transactions_qs = (
        Transaction.objects.filter(user=request.user)
        .select_related('plan')
        .order_by('-created_at')
    )
    paginator = Paginator(transactions_qs, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'page_title': 'Transaction History',
    }
    return render(request, 'payments/transaction_history.html', context)


def set_display_country(request, country_code):
    """
    Persist manual display country/currency selection in a cookie.
    Does not affect NGN billing or Paystack settlement.
    """
    from django.http import HttpResponseRedirect
    from django.utils.http import url_has_allowed_host_and_scheme
    from payments.currency_config import COUNTRY_CURRENCY_MAP

    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or '/'
    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = '/'

    response = HttpResponseRedirect(next_url)
    code = (country_code or '').strip().upper()
    if code in COUNTRY_CURRENCY_MAP:
        response.set_cookie(
            'vng_display_country',
            code,
            max_age=365 * 24 * 60 * 60,
            path='/',
            samesite='Lax',
        )
    return response



@login_required
def flutterwave_checkout(request, plan_slug):
    """Initialize Flutterwave checkout for a subscription plan."""
    plan = get_object_or_404(Plan, slug=plan_slug, is_active=True)
    if plan.is_free:
        return redirect('payments:checkout', plan_slug=plan_slug)

    from django.urls import reverse
    from payments.flutterwave_services import initialize_flutterwave_transaction
    try:
        res = initialize_flutterwave_transaction(
            request.user,
            plan,
            callback_url=request.build_absolute_uri(reverse('payments:flutterwave_callback')),
            country_code=request.COOKIES.get('vng_display_country', 'NG'),
        )
        return redirect(res['authorization_url'])
    except Exception as exc:
        messages.error(request, str(exc))
        return redirect('payments:checkout_review', plan_slug=plan_slug)


@login_required
def flutterwave_service_checkout(request, service_key):
    """Initialize Flutterwave Pay-As-You-Go checkout for a platform service."""
    from payments.flutterwave_services import initialize_flutterwave_service_checkout
    site_settings = SiteSettings.get()
    price = site_settings.get_service_price(service_key)
    if not price or price <= 0:
        messages.error(request, "Invalid or free service selected.")
        return redirect('payments:plans')

    from django.urls import reverse
    try:
        res = initialize_flutterwave_service_checkout(
            request.user,
            service_key,
            price,
            callback_url=request.build_absolute_uri(reverse('payments:flutterwave_callback')),
            country_code=request.COOKIES.get('vng_display_country', 'NG'),
        )
        return redirect(res['authorization_url'])
    except Exception as exc:
        messages.error(request, str(exc))
        return redirect('payments:service_checkout_review', service_key=service_key)


@login_required
def flutterwave_callback(request):
    """Handle Flutterwave redirect callback after payment."""
    tx_ref = request.GET.get('tx_ref', '').strip()
    transaction_id = request.GET.get('transaction_id', '').strip()
    status_param = request.GET.get('status', '').strip().lower()

    if not tx_ref or status_param == 'cancelled':
        messages.warning(request, _("Flutterwave payment was cancelled."))
        return redirect('payments:plans')

    from payments.flutterwave_services import verify_flutterwave_transaction
    try:
        res = verify_flutterwave_transaction(tx_ref, transaction_id=transaction_id or None)
        if res.get('status') == 'success':
            txn = res.get('transaction')
            request.session['payment_success'] = {
                'order_name': txn.plan.localized_name if (txn and txn.plan) else ((txn.paystack_response or {}).get('service_key', 'Service') if txn else 'Service'),
                'amount_naira': int(txn.amount_naira) if txn else 0,
                'reference': (txn.paystack_reference or txn.reference) if txn else tx_ref,
            }
            return redirect('payments:payment_success')
        messages.error(request, "Flutterwave payment could not be verified.")
    except Exception as exc:
        messages.error(request, f"Flutterwave verification error: {exc}")
    return redirect('payments:plans')


@csrf_exempt
def flutterwave_webhook(request):
    """Handle Flutterwave webhook notifications."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    from payments.flutterwave_services import verify_flutterwave_webhook, verify_flutterwave_transaction
    verif_hash = request.headers.get('verif-hash', '')
    if not verify_flutterwave_webhook(verif_hash):
        return JsonResponse({'error': 'Invalid signature'}, status=401)

    try:
        payload = json.loads(request.body.decode('utf-8'))
        data = payload.get('data') or {}
        tx_ref = data.get('tx_ref')
        tx_id = data.get('id')
        if tx_ref:
            verify_flutterwave_transaction(tx_ref, transaction_id=str(tx_id) if tx_id else None)
    except Exception as exc:
        logger.warning("Flutterwave webhook processing error: %s", exc)
    return JsonResponse({'status': 'ok'})
