
# payments/models.py
from django.conf import settings
import uuid
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator
from users.models import User


class SiteSettings(models.Model):
    """
    Singleton model — only one row ever exists.
    Admin edits this row to control global free-tier limits and service entitlements.
    """
    SERVICE_ACCESS_CHOICES = (
        ('paid', 'Paid / Consumes Credit'),
        ('free', 'Free / Complimentary'),
    )

    free_tier_enabled = models.BooleanField(
        default=True,
        help_text="Master toggle to enable or disable the starter free check quota."
    )
    free_check_limit = models.PositiveIntegerField(
        default=2,
        help_text="Number of free checks an unsubscribed user gets per window."
    )
    free_check_window_days = models.PositiveIntegerField(
        default=30,
        help_text="Rolling window in days for the free check quota."
    )
    maintenance_mode = models.BooleanField(
        default=False,
        help_text="Put the payment system into maintenance mode (disables checkout)."
    )

    # Master switches for platform services
    service_quick_check = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Person Quick-Check in Employer Portal"
    )
    service_staff_check = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Staff Background Check (Single & Bulk)"
    )
    service_bulk_upload = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Bulk CSV Employee Checks"
    )
    service_business_verification = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Business / CAC Verification"
    )
    service_public_check = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Public Header Search (/check/)"
    )
    service_certificate_creation = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Certificate / TrustPass Creation"
    )
    service_certificate_verify = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Employer Workforce Certificate Verification"
    )
    service_monitoring = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Certificate Monitoring Services (TrustPass)"
    )
    service_police_dossier = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='paid',
        help_text="Official Police & Bank Evidence Dossier Generation"
    )
    # Tier 2 Verified Merchant / Trust Badge
    merchant_badge_enabled = models.BooleanField(
        default=True,
        help_text="Master switch: turn on/off Tier 2 Verified Merchant applications across the platform"
    )
    service_merchant_badge = models.CharField(
        max_length=10,
        choices=SERVICE_ACCESS_CHOICES,
        default='free',
        help_text="Merchant Trust Badge pricing model (free or paid subscription)"
    )
    price_merchant_badge_monthly = models.PositiveIntegerField(
        default=2500,
        help_text="Monthly fee in Naira for maintaining an active Verified Merchant Trust Badge (if paid)"
    )
    merchant_badge_trial_days = models.PositiveIntegerField(
        default=30,
        help_text="Free trial duration in days upon initial approval before subscription billing applies"
    )

    # Pay-As-You-Go Per-Service Pricing (in Naira ₦)
    price_public_check = models.PositiveIntegerField(
        default=500,
        help_text="Single Public / Header Search price in Naira"
    )
    price_person_check = models.PositiveIntegerField(
        default=500,
        help_text="Employer Person Quick-Check price in Naira"
    )
    price_staff_check_standard = models.PositiveIntegerField(
        default=1500,
        help_text="Standard Staff Background Check price in Naira"
    )
    price_staff_check_enhanced = models.PositiveIntegerField(
        default=3500,
        help_text="Enhanced Staff Background Check price in Naira"
    )
    price_trustpass_1yr = models.PositiveIntegerField(
        default=1500,
        help_text="1-Year Standard TrustPass Certificate price in Naira"
    )
    price_trustpass_3yr = models.PositiveIntegerField(
        default=3500,
        help_text="3-Year Enhanced TrustPass Certificate price in Naira"
    )
    price_verification_basic = models.PositiveIntegerField(
        default=1500,
        help_text="Basic Identity/Address Verification price in Naira"
    )
    price_verification_business = models.PositiveIntegerField(
        default=3500,
        help_text="CAC Business / Corporate Diligence price in Naira"
    )
    price_certificate_verify = models.PositiveIntegerField(
        default=500,
        help_text="Employer Certificate Status Check price in Naira"
    )
    price_monitoring_annual = models.PositiveIntegerField(
        default=3000,
        help_text="Annual Certificate Monitoring Services (TrustPass) price per staff member in Naira"
    )
    price_bulk_check_per_row = models.PositiveIntegerField(
        default=350,
        help_text="Bulk CSV screening price per candidate row in Naira"
    )
    price_police_dossier = models.PositiveIntegerField(
        default=1000,
        help_text="Official Police & Bank Evidence Dossier fee in Naira"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        status = f"free limit: {self.free_check_limit}" if self.free_tier_enabled else "free limit: Disabled"
        return f"Site Settings ({status}, Quick-Check: {self.service_quick_check}, Public Check: {self.service_public_check})"

    @classmethod
    def get(cls):
        """Always returns the singleton instance, creating it if absent."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def is_service_free(self, service: str) -> bool:
        """Returns True if the service is globally configured as complimentary."""
        if service in ('fraud_report', 'misconduct_report'):
            return True
        mapping = {
            'quick_check': self.service_quick_check,
            'person_check': self.service_quick_check,
            'staff_check': self.service_staff_check,
            'bulk_upload': self.service_bulk_upload,
            'bulk_check': self.service_bulk_upload,
            'verification': self.service_business_verification,
            'business_verification': self.service_business_verification,
            'public_check': self.service_public_check,
            'check': self.service_public_check,
            'certificate': self.service_certificate_creation,
            'trustpass': self.service_certificate_creation,
            'certificate_verify': getattr(self, 'service_certificate_verify', 'paid'),
            'monitoring': self.service_monitoring,
            'police_dossier': getattr(self, 'service_police_dossier', 'paid'),
            'dossier': getattr(self, 'service_police_dossier', 'paid'),
            'evidence_dossier': getattr(self, 'service_police_dossier', 'paid'),
            'merchant_badge': getattr(self, 'service_merchant_badge', 'free'),
            'seller_badge': getattr(self, 'service_merchant_badge', 'free'),
        }
        mode = mapping.get(service, 'paid')
        return mode == 'free'

    def get_service_price(self, service: str, tier: str = 'standard') -> int:
        """Returns the Pay-As-You-Go price in Naira for a service and tier."""
        tier_clean = str(tier or 'standard').lower()
        if service in ('public_check', 'check'):
            return self.price_public_check
        elif service in ('person_check', 'quick_check'):
            return self.price_person_check
        elif service == 'staff_check':
            return self.price_staff_check_enhanced if tier_clean == 'enhanced' else self.price_staff_check_standard
        elif service in ('certificate', 'trustpass'):
            return self.price_trustpass_3yr if tier_clean in ('enhanced', '3yr', '3_years', '3') else self.price_trustpass_1yr
        elif service in ('verification', 'business_verification'):
            if tier_clean in ('business', 'cac', 'corporate', 'full_check', 'property', 'vehicle'):
                return self.price_verification_business
            return self.price_verification_basic
        elif service == 'certificate_verify':
            return self.price_certificate_verify
        elif service == 'monitoring':
            return self.price_monitoring_annual
        elif service in ('bulk_upload', 'bulk_check'):
            return self.price_bulk_check_per_row
        elif service in ('police_dossier', 'dossier', 'evidence_dossier'):
            if self.is_service_free('police_dossier'):
                return 0
            return self.price_police_dossier
        elif service in ('merchant_badge', 'seller_badge'):
            return getattr(self, 'price_merchant_badge_monthly', 2500)
        return 0


class PlatformConfiguration(models.Model):
    """
    Singleton — platform-wide branding and configuration.
    One row only; use PlatformConfiguration.get() everywhere.
    """
    # Branding
    platform_name = models.CharField(max_length=100, default='VerifyNG')
    tagline = models.CharField(max_length=255, blank=True, default='Nigeria\'s Public Trust & Safety Platform')
    logo = models.ImageField(upload_to='platform/branding/', null=True, blank=True, help_text='Main platform logo')
    favicon = models.ImageField(upload_to='platform/branding/', null=True, blank=True, help_text='Browser favicon (32x32 ICO or PNG)')
    logo_alt_text = models.CharField(max_length=100, blank=True, default='VerifyNG Logo')

    # Contact & Identity
    company_name = models.CharField(max_length=200, blank=True, default='VerifyNG Limited')
    company_reg_number = models.CharField(max_length=50, blank=True, help_text='CAC Registration Number')
    support_email = models.EmailField(blank=True, default='support@verifyng.com')
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_address = models.TextField(blank=True)

    # Social Links
    twitter_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    whatsapp_number = models.CharField(max_length=20, blank=True, help_text='WhatsApp business number (e.g. +2349012345678)')

    # SEO / Meta
    meta_description = models.TextField(blank=True, max_length=160)
    meta_keywords = models.TextField(blank=True, help_text='Comma-separated keywords')

    # System
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(blank=True, default='Platform undergoing scheduled maintenance. We\'ll be back shortly.')
        # ── Per-service kill switches ─────────────────────────────────────────────
    service_check_suspended = models.BooleanField(
        default=False,
        help_text="Suspend the public CHECK service platform-wide."
    )
    service_report_suspended = models.BooleanField(
        default=False,
        help_text="Suspend the REPORT (fraud report submission) service platform-wide."
    )
    service_verify_suspended = models.BooleanField(
        default=False,
        help_text="Suspend the VERIFY (trust profile) service platform-wide."
    )
    service_employment_suspended = models.BooleanField(
        default=False,
        help_text="Suspend the EMPLOYMENT verification service platform-wide."
    )
    service_suspension_message = models.TextField(
        blank=True,
        default='This service is temporarily unavailable. Please try again later.',
        help_text="Message shown to users when a service is suspended."
    )
    free_access_mode = models.BooleanField(
        default=False,
        help_text="Master toggle: when True, all users can perform checks and verifications for free without subscription or quota restrictions."
    )
    footer_copyright_text = models.CharField(max_length=255, blank=True, default='© 2024 VerifyNG Limited. All rights reserved.')

    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        'users.User', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='platform_config_updates'
    )

    class Meta:
        verbose_name = 'Platform Configuration'
        verbose_name_plural = 'Platform Configuration'

    def __str__(self):
        return f"Platform Config: {self.platform_name}"

    @classmethod
    def get(cls):
        """Returns the singleton instance, creating defaults if absent."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


def _auto_translate_text(text, target_lang):
    """Translate dynamic database text via gettext first, then cached GoogleTranslator."""
    if not text or not target_lang or target_lang.startswith('en'):
        return text
    from django.utils.translation import gettext as _
    po_translated = _(text)
    if po_translated and po_translated != text:
        return po_translated
    import hashlib
    from django.core.cache import cache
    lang_code = target_lang.split('-')[0].lower()
    cache_key = f"auto_tr:{lang_code}:{hashlib.md5(text.encode('utf-8')).hexdigest()}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # 1. Production paid translation APIs (zero rate-limit fallback)
    from django.conf import settings
    import requests as _requests
    deepl_key = getattr(settings, 'DEEPL_API_KEY', '').strip()
    gtrans_key = getattr(settings, 'GOOGLE_TRANSLATE_API_KEY', '').strip()
    if deepl_key:
        try:
            deepl_url = 'https://api-free.deepl.com/v2/translate' if deepl_key.endswith(':fx') else 'https://api.deepl.com/v2/translate'
            r = _requests.post(
                deepl_url,
                headers={'Authorization': f'DeepL-Auth-Key {deepl_key}'},
                data={'text': text, 'target_lang': lang_code.upper()},
                timeout=8,
            )
            if r.status_code == 200:
                tr_text = (r.json().get('translations') or [{}])[0].get('text')
                if tr_text:
                    cache.set(cache_key, tr_text, timeout=604800)
                    return tr_text
        except Exception:
            pass
    elif gtrans_key:
        try:
            r = _requests.post(
                'https://translation.googleapis.com/language/translate/v2',
                params={'key': gtrans_key},
                json={'q': text, 'target': lang_code, 'format': 'text'},
                timeout=8,
            )
            if r.status_code == 200:
                tr_text = (r.json().get('data', {}).get('translations') or [{}])[0].get('translatedText')
                if tr_text:
                    cache.set(cache_key, tr_text, timeout=604800)
                    return tr_text
        except Exception:
            pass

    try:
        from deep_translator import MyMemoryTranslator, GoogleTranslator
        mm_target = 'fr-FR' if lang_code == 'fr' else lang_code
        if len(text) <= 450:
            try:
                translated = MyMemoryTranslator(source='en-US', target=mm_target).translate(text)
            except Exception:
                translated = GoogleTranslator(source='auto', target=lang_code).translate(text)
        else:
            # Batch lines into <=450 char chunks to minimize HTTP calls
            lines = text.splitlines()
            chunks = []
            buf = []
            buf_len = 0
            for line in lines:
                s = line.strip()
                if buf_len + len(s) + 3 > 350 and buf:
                    chunks.append('\n'.join(buf))
                    buf = [s]
                    buf_len = len(s)
                else:
                    buf.append(s)
                    buf_len += len(s) + 3
            if buf:
                chunks.append('\n'.join(buf))

            import time
            tr_chunks = []
            for idx, ch in enumerate(chunks):
                if not ch.strip():
                    tr_chunks.append(ch)
                    continue
                if idx > 0:
                    time.sleep(0.25)
                if len(ch) <= 350:
                    try:
                        res_ch = MyMemoryTranslator(source='en-US', target=mm_target).translate(ch)
                        tr_chunks.append(res_ch or ch)
                    except Exception:
                        try:
                            tr_chunks.append(GoogleTranslator(source='auto', target=lang_code).translate(ch) or ch)
                        except Exception:
                            tr_chunks.append(ch)
                else:
                    parts = [ch[i:i+350] for i in range(0, len(ch), 350)]
                    tr_parts = []
                    for p_idx, p in enumerate(parts):
                        if p_idx > 0:
                            time.sleep(0.25)
                        try:
                            tr_parts.append(MyMemoryTranslator(source='en-US', target=mm_target).translate(p) or p)
                        except Exception:
                            try:
                                tr_parts.append(GoogleTranslator(source='auto', target=lang_code).translate(p) or p)
                            except Exception:
                                tr_parts.append(p)
                    tr_chunks.append(' '.join(tr_parts))
            translated = '\n'.join(tr_chunks)
        if translated and translated != text:
            cache.set(cache_key, translated, 60 * 60 * 24 * 7)
            return translated
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("auto_tr error: %s", exc)
    return text


class Plan(models.Model):
    INTERVAL_CHOICES = (
        ('one_time', 'One-Time'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    )

    name = models.CharField(max_length=100, unique=True)
    name_fr = models.CharField(max_length=100, blank=True, default='', help_text="French plan name (optional)")
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    description_fr = models.TextField(blank=True, default='', help_text="French plan description (optional)")

    @property
    def localized_name(self):
        from django.utils.translation import get_language
        lang = get_language() or ''
        if lang.startswith('fr') and self.name_fr:
            return self.name_fr
        if lang and not lang.startswith('en'):
            return _auto_translate_text(self.name, lang)
        return self.name

    @property
    def localized_description(self):
        from django.utils.translation import get_language
        lang = get_language() or ''
        if lang.startswith('fr') and self.description_fr:
            return self.description_fr
        if lang and not lang.startswith('en'):
            return _auto_translate_text(self.description, lang)
        return self.description
    price_kobo = models.PositiveIntegerField(
        default=0,
        help_text="Price in kobo (100 kobo = ₦1). Set 0 for a free plan."
    )
    credit_value_naira = models.PositiveIntegerField(
        default=0,
        help_text="Monthly service credit loaded into the user wallet in Naira (e.g. 40000 for a ₦25,000 plan). If 0, defaults to plan price."
    )
    currency = models.CharField(max_length=3, default='NGN')
    interval = models.CharField(
        max_length=10,
        choices=INTERVAL_CHOICES,
        default='monthly'
    )
    check_limit = models.IntegerField(
        default=10,
        validators=[MinValueValidator(-1)],
        help_text="Number of checks allowed per period. -1 means unlimited."
    )
    paystack_plan_code = models.CharField(
        max_length=100,
        blank=True,
        help_text="Paystack plan code for recurring subscriptions (auto-populated)."
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(
        default=False,
        help_text="Highlight this plan as recommended on the plans page."
    )
    display_order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first."
    )

    # Dynamic Service Entitlements (Services included/covered dynamically by this plan)
    # Stored as JSON list of allowed service codes. If None or empty, defaults to general check limit services.
    allowed_services = models.JSONField(
        default=list,
        blank=True,
        help_text="List of service keys permitted/included under this plan without separate pay-as-you-go charge."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active_record = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'price_kobo']
        verbose_name = 'Plan'
        verbose_name_plural = 'Plans'

    def __str__(self):
        return f"{self.name} (₦{self.price_naira:,.0f}/{self.get_interval_display()})"

    @property
    def price_naira(self):
        return self.price_kobo / 100

    @property
    def is_free(self):
        return self.price_kobo == 0

    @property
    def has_unlimited_checks(self):
        return self.check_limit == -1

    @property
    def monthly_wallet_credit(self) -> int:
        if self.credit_value_naira and self.credit_value_naira > 0:
            return self.credit_value_naira
        return int(self.price_naira)

    def includes_service(self, service_code: str) -> bool:
        """
        Returns True if this plan explicitly grants entitlement to the requested service.
        Normalizes aliases (e.g. 'bulk_upload' <-> 'bulk_candidate_screening').
        If allowed_services is empty, defaults to standard check services (person_check, staff_check_standard, public_check).
        """
        allowed = self.allowed_services or []
        if not allowed:
            # Fallback for legacy plans before explicit service assignment
            default_checks = [
                'public_check', 'person_check', 'staff_check_standard'
            ]
            return service_code in default_checks

        # Normalize aliases
        aliases = [service_code]
        if service_code in ('bulk_upload', 'bulk_check', 'bulk_screening', 'bulk_candidate_screening'):
            aliases.extend(['bulk_upload', 'bulk_check', 'bulk_screening', 'bulk_candidate_screening'])
        elif service_code in ('monitoring', 'certificate_monitoring'):
            aliases.extend(['monitoring', 'certificate_monitoring'])
        elif service_code in ('property_due_diligence', 'vehicle_due_diligence', 'full_due_diligence'):
            aliases.extend(['property_due_diligence', 'vehicle_due_diligence', 'full_due_diligence'])
        elif service_code in ('verification', 'business_verification', 'corporate_due_diligence'):
            aliases.extend(['verification', 'business_verification', 'corporate_due_diligence'])
        elif service_code in ('document_identity_verification', 'identity_verification'):
            aliases.extend(['document_identity_verification', 'identity_verification', 'verification'])
        elif service_code in ('certificate_verify', 'verify_workforce_certificate'):
            aliases.extend(['certificate_verify', 'verify_workforce_certificate'])
        elif service_code in ('quick_check', 'person_check', 'tenant_screening'):
            aliases.extend(['quick_check', 'person_check', 'tenant_screening'])
        elif service_code in ('public_check', 'check', 'record_lookup'):
            aliases.extend(['public_check', 'check', 'record_lookup'])
        elif service_code in ('staff_check', 'staff_check_enhanced'):
            aliases.extend(['staff_check', 'staff_check_enhanced'])
        elif service_code in ('staff_check_standard',):
            aliases.extend(['staff_check_standard', 'staff_check'])
        elif service_code in ('certificate', 'trustpass', 'trustpass_standard'):
            aliases.extend(['certificate', 'trustpass', 'trustpass_standard'])
        elif service_code in ('trustpass_enhanced',):
            aliases.extend(['trustpass_enhanced', 'certificate', 'trustpass'])
        elif service_code in ('police_dossier', 'dossier', 'evidence_dossier'):
            aliases.extend(['police_dossier', 'dossier', 'evidence_dossier'])
        elif service_code in ('merchant_badge', 'seller_badge'):
            aliases.extend(['merchant_badge', 'seller_badge'])

        return any(a in allowed for a in aliases)


class PlanFeature(models.Model):
    """Bullet-point features displayed on the plan card. Fully admin-managed."""
    plan = models.ForeignKey(
        Plan,
        on_delete=models.CASCADE,
        related_name='features'
    )
    feature_text = models.CharField(max_length=200)
    feature_text_fr = models.CharField(max_length=200, blank=True, default='', help_text="French feature text (optional)")

    @property
    def localized_feature_text(self):
        from django.utils.translation import get_language
        lang = get_language() or ''
        if lang.startswith('fr') and self.feature_text_fr:
            return self.feature_text_fr
        if lang and not lang.startswith('en'):
            return _auto_translate_text(self.feature_text, lang)
        return self.feature_text
    is_included = models.BooleanField(
        default=True,
        help_text="False = feature is crossed out (not included in this plan)."
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order']
        verbose_name = 'Plan Feature'
        verbose_name_plural = 'Plan Features'

    def __str__(self):
        prefix = '✓' if self.is_included else '✗'
        return f"{prefix} {self.feature_text} ({self.plan.name})"


class Subscription(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
        ('past_due', 'Past Due'),
        ('pending', 'Pending'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='subscriptions'
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name='subscriptions'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    paystack_subscription_code = models.CharField(max_length=100, blank=True)
    paystack_customer_code = models.CharField(max_length=100, blank=True)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    checks_used = models.PositiveIntegerField(
        default=0,
        help_text="Number of checks consumed during the current subscription billing period."
    )
    PAYMENT_METHOD_CHOICES = (
        ('paystack', 'Paystack Online'),
        ('manual_transfer', 'Direct Bank Transfer'),
        ('admin_grant', 'Admin Complimentary'),
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='paystack',
        db_index=True,
    )
    manual_transfer_ref = models.CharField(
        max_length=100,
        blank=True,
        help_text="Sender reference, depositor name, or transaction session ID."
    )
    manual_receipt = models.FileField(
        upload_to='subscription_receipts/%Y/%m/',
        null=True,
        blank=True,
        help_text="Uploaded payment receipt or bank transfer screenshot."
    )
    admin_notes = models.TextField(
        blank=True,
        help_text="Reason for rejection or admin verification notes."
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='approved_subscriptions',
        help_text="Admin officer who reviewed and approved or rejected this payment."
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when payment was approved and activated."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'

    def __str__(self):
        return f"{self.user.username} — {self.plan.name} ({self.get_status_display()})"

    @property
    def is_currently_active(self):
        if self.status != 'active':
            return False
        if self.current_period_end and timezone.now() > self.current_period_end:
            return False
        return True

    @property
    def days_remaining(self):
        if not self.current_period_end:
            return None
        delta = self.current_period_end - timezone.now()
        return max(0, delta.days)

    @property
    def remaining_checks(self):
        if self.plan.has_unlimited_checks:
            return 'Unlimited'
        return max(0, self.plan.check_limit - self.checks_used)


class Transaction(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('abandoned', 'Abandoned'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='transactions'
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )
    reference = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text="VerifyNG-generated unique reference sent to Paystack."
    )
    paystack_reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="Paystack's own transaction reference."
    )
    amount_kobo = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=3, default='NGN')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    failure_reason = models.TextField(blank=True)
    paystack_response = models.JSONField(
        default=dict,
        blank=True,
        help_text="Full Paystack API response stored for audit."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'

    def __str__(self):
        return f"{self.reference} — ₦{self.amount_naira:,.0f} ({self.get_status_display()})"

    @property
    def amount_naira(self):
        return self.amount_kobo / 100

    @property
    def reason(self) -> str:
        """User or admin provided reason / note associated with this transaction."""
        meta = (self.paystack_response or {}).get('data', {}).get('metadata', {})
        if not meta and isinstance(self.paystack_response, dict):
            meta = self.paystack_response.get('metadata', {})
        reason = meta.get('reason', '')
        if not reason:
            service = meta.get('service')
            if service in ('police_dossier', 'dossier', 'evidence_dossier'):
                report_ref = meta.get('report_ref')
                tracking_id = meta.get('tracking_id')
                if report_ref:
                    return f"Petition Report: {report_ref}"
                elif tracking_id:
                    return f"Dossier: {tracking_id}"
        return reason

    @property
    def item_display_name(self) -> str:
        """
        Human-friendly item or plan name for display across dashboards and transaction history.
        Replaces 'Unknown Plan' with meaningful service descriptions or 'Direct Payment'.
        """
        if self.plan:
            return self.plan.name

        meta = (self.paystack_response or {}).get('data', {}).get('metadata', {})
        if not meta and isinstance(self.paystack_response, dict):
            meta = self.paystack_response.get('metadata', {})

        if self.reference and self.reference.startswith('VNG-SUB-CREDIT-'):
            plan_name = meta.get('plan_name')
            return f"{plan_name} Credit Allowance" if plan_name else "Subscription Credit Allowance"

        if self.reference and self.reference.startswith('VNG-BAL-'):
            if meta.get('type') == 'admin_manual_topup':
                topup_reason = (meta.get('reason') or '').strip()
                if topup_reason and topup_reason.lower() not in ('admin wallet top-up', 'admin manual wallet credit'):
                    return topup_reason
                return "Admin Wallet Top-Up"
            return "Pre-Paid Account Balance"

        service = meta.get('service')
        tier = meta.get('tier', '')

        if service in ('verification', 'business_verification'):
            if tier in ('full_check', 'business', 'business_cac', 'cac', 'corporate', 'property', 'vehicle', 'contract') or self.amount_naira >= 3500:
                return "Due Diligence Verification"
            return "Identity Verification"
        elif service == 'certificate':
            return "TrustPass Clearance Certificate"
        elif service == 'staff_check':
            return "Staff Background Check"
        elif service in ('public_check', 'check'):
            return "Public Record Lookup"
        elif service in ('person_check', 'quick_check'):
            return "Quick Identity Check"
        elif service == 'topup':
            return "Account Top-Up"
        elif service == 'certificate_verify':
            return "Certificate Verification"
        elif service == 'monitoring':
            cert_id = meta.get('certificate_id', '')
            if cert_id:
                return f"Certificate Monitoring — {cert_id}"
            return "Certificate Monitoring Service"
        elif service in ('bulk_upload', 'bulk_check'):
            return "Bulk Candidate Screening"
        elif service in ('police_dossier', 'dossier', 'evidence_dossier'):
            return "Official Police Petition & Section 84 Dossier"

        return "Direct Payment"


class FreeUsageQuota(models.Model):
    """
    Tracks free check usage per user.
    Reset logic driven by SiteSettings.free_check_window_days.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='free_quota'
    )
    checks_used = models.PositiveIntegerField(default=0)
    quota_period_start = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Free Usage Quota'
        verbose_name_plural = 'Free Usage Quotas'

    def __str__(self):
        return f"{self.user.username} — {self.checks_used} checks used"

    def reset_if_expired(self):
        settings = SiteSettings.get()
        window = settings.free_check_window_days
        elapsed = (timezone.now() - self.quota_period_start).days
        if elapsed >= window:
            self.checks_used = 0
            self.quota_period_start = timezone.now()
            self.save(update_fields=['checks_used', 'quota_period_start', 'updated_at'])

    @classmethod
    def for_user(cls, user):
        obj, _ = cls.objects.get_or_create(user=user)
        obj.reset_if_expired()
        return obj


class PaymentAuditLog(models.Model):
    """
    Immutable audit log for all payment-related events.
    Never delete or update rows — append only.
    """
    ACTION_CHOICES = (
        ('CHECKOUT_INITIATED', 'Checkout Initiated'),
        ('PAYMENT_SUCCESS', 'Payment Success'),
        ('PAYMENT_FAILED', 'Payment Failed'),
        ('SUBSCRIPTION_ACTIVATED', 'Subscription Activated'),
        ('SUBSCRIPTION_CANCELLED', 'Subscription Cancelled'),
        ('FREE_PLAN_ACTIVATED', 'Free Plan Activated'),
        ('WEBHOOK_RECEIVED', 'Webhook Event Received'),
        ('WEBHOOK_SUBSCRIPTION_DISABLED', 'Webhook: Subscription Disabled'),
        ('WEBHOOK_PAYMENT_FAILED', 'Webhook: Payment Failed'),
    )

    action = models.CharField(max_length=60, choices=ACTION_CHOICES, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payment_audit_logs',
    )
    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Payment Audit Log'
        verbose_name_plural = 'Payment Audit Logs'

    def __str__(self):
        return f"{self.action} — {self.user} at {self.timestamp:%Y-%m-%d %H:%M}"


class NigerianBank(models.Model):
    """
    Registry of licensed Nigerian banks and fintech institutions.
    Populated directly from the Central Bank of Nigeria / Paystack bank directory.
    """
    name = models.CharField(max_length=150, db_index=True)
    slug = models.SlugField(max_length=150, blank=True)
    code = models.CharField(max_length=20, db_index=True, help_text="NUBAN 3-digit to 6-digit sort code")
    nibss_code = models.CharField(max_length=20, blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Nigerian Bank'
        verbose_name_plural = 'Nigerian Banks'
        constraints = [
            models.UniqueConstraint(fields=['code', 'name'], name='unique_bank_code_name')
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class VerifiedBankAccount(models.Model):
    """
    Permanent database vault for verified NUBAN account inquiries.
    Eliminates repeat Paystack API charges by caching resolved account holder names forever.
    """
    account_number = models.CharField(max_length=10, db_index=True)
    bank_code = models.CharField(max_length=20, db_index=True)
    bank_name = models.CharField(max_length=150)
    account_name = models.CharField(max_length=255, help_text="Official legal account holder name from NIBSS switch")
    verified_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-verified_at']
        verbose_name = 'Verified Bank Account'
        verbose_name_plural = 'Verified Bank Accounts'
        constraints = [
            models.UniqueConstraint(fields=['account_number', 'bank_code'], name='unique_verified_account_per_bank')
        ]

    def __str__(self):
        return f"{self.account_number} ({self.bank_name}) — {self.account_name}"


class MerchantProfile(models.Model):
    """
    Tier 2 Verified Merchant / Trust Badge model.
    Enables solopreneurs, hustlers, and corporate businesses to obtain a public
    digital trust badge (verifyng.com/v/<store_slug>) with webcam live verification.
    """
    MERCHANT_TYPES = (
        ('individual', 'Individual Merchant / Solopreneur'),
        ('business', 'Corporate Business (CAC / Registered Company)'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('active', 'Verified & Active'),
        ('disputed', 'Under Customer Dispute'),
        ('under_dispute', 'Under Customer Dispute'),
        ('rejected', 'Application Rejected'),
        ('suspended', 'Suspended / Revoked'),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='merchant_profile'
    )
    merchant_type = models.CharField(max_length=20, choices=MERCHANT_TYPES, default='individual')
    store_name = models.CharField(max_length=150, help_text="Public store, shop, or brand name")
    store_slug = models.SlugField(max_length=150, unique=True, db_index=True, help_text="Public short URL identifier (e.g. amaka_thrift)")
    category = models.CharField(max_length=100, default='General Retail')
    description = models.TextField(blank=True, help_text="Short business bio / product description")
    logo_image = models.ImageField(upload_to='merchant_logos/%Y/%m/', blank=True, null=True, help_text="Store logo or brand avatar")

    # Multi-channel contact & social handles
    whatsapp_number = models.CharField(max_length=30, blank=True, help_text="Direct WhatsApp business contact (e.g. 08012345678 or +234...)")
    is_whatsapp_verified = models.BooleanField(default=False, help_text="Whether WhatsApp line was verified via OTP")
    website_or_linktree = models.URLField(blank=True, help_text="Store website, Instagram Linktree, or catalog URL")
    social_links = models.JSONField(default=dict, blank=True, help_text="Dictionary of handles (instagram, tiktok, facebook, twitter)")

    # Individual Government Identity (For Hustlers / Solopreneurs / Social Sellers)
    id_country = models.CharField(
        max_length=10,
        blank=True,
        default='NG',
        help_text="Country of document issuance (e.g. NG, GH, KE, ZA)"
    )
    id_type = models.CharField(
        max_length=50,
        blank=True,
        default='nin',
        choices=(
            ('nin', 'National Identity Number (NIN) - Nigeria'),
            ('drivers_license', "Driver's License (FRSC)"),
            ('passport', 'International Passport'),
            ('voters_card', "Permanent Voter's Card (PVC)"),
            ('national_id', 'National Identity Card (Pan-African)'),
        ),
        help_text="Official government identity document type"
    )
    id_number = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Official identity number (e.g. 11-digit NIN, Passport No)"
    )
    id_document = models.FileField(
        upload_to='merchant_ids/%Y/%m/',
        blank=True,
        null=True,
        help_text="Government ID card, slip, or booklet photo/PDF"
    )
    use_verified_id = models.BooleanField(
        default=False,
        help_text="Whether application uses user's existing verified personal identity from UserProfile"
    )
    identity_verification_status = models.CharField(
        max_length=20,
        default='pending',
        choices=(
            ('pending', 'Pending Verification'),
            ('verified', 'Verified via Live Registry / Smile ID'),
            ('rejected', 'Declined'),
            ('manual_review', 'Manual Compliance Review'),
        )
    )
    identity_reference = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Smile ID or registry verification job reference"
    )

    # Corporate & Business Registration (CAC / African Registry)
    use_verified_business = models.BooleanField(
        default=False,
        help_text="Whether application uses user's existing verified employer profile"
    )
    business_country = models.CharField(
        max_length=10,
        blank=True,
        default='NG',
        help_text="Country of business incorporation (e.g. NG, GH, KE, ZA)"
    )
    business_reg_number = models.CharField(
        max_length=100,
        blank=True,
        default='',
        help_text="Corporate registration number (RC / BN / Business Reg No)"
    )
    cac_document = models.FileField(
        upload_to='merchant_cac/%Y/%m/',
        blank=True,
        null=True,
        help_text="Certificate of incorporation / CAC status report"
    )

    # Business Operating Location & Physical Store Address (Optional & Switchable)
    display_location = models.BooleanField(
        default=False,
        help_text="Show verified business location or store address on public trust seal"
    )
    operating_state = models.CharField(max_length=50, blank=True, default='', help_text="Operating State in Nigeria (e.g. Lagos, Edo, FCT - Abuja)")
    city_town = models.CharField(max_length=100, blank=True, default='', help_text="City or Town (e.g. Ikeja, Lekki, Benin City, Wuse 2)")
    physical_address = models.CharField(max_length=255, blank=True, default='', help_text="Walk-in store/studio/office street address (optional)")

    # Settlement Banking (Pan-African & NIBSS Verified)
    bank_country = models.CharField(
        max_length=10,
        default='NG',
        blank=True,
        help_text="Settlement country (e.g. NG, GH, KE, ZA, RW, CI, SN, CM, BJ)"
    )
    bank_name = models.CharField(max_length=150)
    bank_code = models.CharField(max_length=20, blank=True, default='')
    bank_account = models.CharField(max_length=35, help_text="Account number, NUBAN, or Mobile Money number")
    bank_account_name = models.CharField(max_length=255, help_text="Official verified account name")
    display_bank_on_seal = models.BooleanField(
        default=True,
        help_text="Show verified settlement bank name & masked NUBAN on public trust seal (Merchant Preference)"
    )

    # Pending Settlement Bank Change Request (Requires Admin Approval)
    has_pending_bank_change = models.BooleanField(default=False)
    pending_bank_name = models.CharField(max_length=150, blank=True, default='')
    pending_bank_code = models.CharField(max_length=20, blank=True, default='')
    pending_bank_account = models.CharField(max_length=10, blank=True, default='')
    pending_bank_account_name = models.CharField(max_length=255, blank=True, default='')
    pending_bank_requested_at = models.DateTimeField(null=True, blank=True)
    pending_bank_rejection_reason = models.TextField(blank=True, default='')

    # Live Physical Presence Proof (Webcam or Selfie holding ID/Store Card)
    selfie_image = models.ImageField(
        upload_to='merchant_selfies/%Y/%m/',
        help_text="Live webcam photo or selfie verifying store owner identity"
    )

    # Life-cycle & Subscription Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    rejection_reason = models.TextField(blank=True, default='')
    trial_ends_at = models.DateTimeField(null=True, blank=True, help_text="Free trial expiration date")
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_merchants'
    )

    # Telemetry and Submission Metadata
    submission_ip = models.GenericIPAddressField(null=True, blank=True)
    submission_device = models.CharField(max_length=100, blank=True, default='')
    submission_browser = models.CharField(max_length=100, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Merchant Trust Profile'
        verbose_name_plural = 'Merchant Trust Profiles'

    def __str__(self):
        return f"{self.store_name} ({self.get_status_display()}) — {self.user.username}"


class ExchangeRate(models.Model):
    """
    Additive indicative exchange-rate table (base NGN -> target African currency).
    Never alters NGN base pricing or Paystack settlement amounts.
    """
    base_currency = models.CharField(max_length=3, default='NGN', editable=False)
    target_currency = models.CharField(max_length=3, unique=True, db_index=True)
    rate = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        help_text="1 NGN = <rate> target_currency"
    )
    source = models.CharField(max_length=64, blank=True, default='manual')
    is_manual_override = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['target_currency']
        verbose_name = 'Exchange Rate'
        verbose_name_plural = 'Exchange Rates'

    def is_fresh(self, max_age_hours: int = 24) -> bool:
        if self.is_manual_override:
            return True
        if not self.updated_at:
            return False
        return (timezone.now() - self.updated_at) <= timezone.timedelta(hours=max_age_hours)

    def __str__(self):
        return f"1 {self.base_currency} = {self.rate} {self.target_currency}"

    @property
    def is_currently_active(self):
        """Returns True if approved and not suspended or under active dispute."""
        return self.status == 'active'

    @property
    def is_under_dispute(self):
        """Returns True if under open customer complaint or formal dispute."""
        return self.status in ('disputed', 'under_dispute')

    @property
    def badge_type_display(self):
        """
        Returns dynamic, status-aware merchant type title for the public seal.
        E.g.:
        - Active: 'Corporate Entity (CAC Verified)' or 'Verified Solopreneur'
        - Pending: 'Corporate Entity (CAC) (Pending Verification)' or 'Solopreneur (Pending Verification)'
        - Suspended: 'Corporate Entity (CAC) (Suspended)' or 'Solopreneur (Suspended)'
        - Rejected: 'Corporate Entity (CAC) (Declined / Unverified)' or 'Solopreneur (Declined / Unverified)'
        - Disputed: 'Corporate Entity (CAC) (Under Dispute)' or 'Solopreneur (Under Dispute)'
        """
        is_cac = self.merchant_type in ('business', 'cac_business')
        base = "Corporate Entity (CAC)" if is_cac else "Solopreneur"

        if self.status == 'active':
            return "Corporate Entity (CAC Verified)" if is_cac else "Verified Solopreneur"
        elif self.status == 'pending':
            return f"{base} (Pending Verification)"
        elif self.status == 'suspended':
            return f"{base} (Suspended)"
        elif self.status == 'rejected':
            return f"{base} (Declined / Unverified)"
        elif self.status in ('disputed', 'under_dispute'):
            return f"{base} (Under Dispute)"
        return base

    @property
    def badge_type_css_class(self):
        """Returns Bootstrap color class based on seal status and business entity type."""
        if self.status == 'active':
            return 'text-primary' if self.merchant_type in ('business', 'cac_business') else 'text-success'
        elif self.status in ('disputed', 'under_dispute'):
            return 'text-warning'
        elif self.status in ('suspended', 'rejected'):
            return 'text-danger'
        return 'text-secondary'

    @property
    def category_display_name(self):
        """Returns the human-friendly business category title."""
        cat_map = {
            'tech_software': 'Software, Web, Mobile & Tech',
            'fashion': 'Fashion, Clothing & Apparel',
            'beauty': 'Beauty, Cosmetics & Hair Care',
            'electronics': 'Phones, Computers & Gadgets',
            'groceries': 'Food, Catering & Groceries',
            'home_living': 'Furniture & Home Decor',
            'creative_media': 'Media, Photography & Design',
            'services': 'Digital & Professional Services',
            'consulting_legal': 'Legal & Business Advisory',
            'automotive': 'Automobile & Logistics',
            'real_estate': 'Real Estate & Construction',
            'education': 'Education, Training & Books',
            'health': 'Health, Pharmacy & Wellness',
            'travel_hospitality': 'Travel & Hospitality',
            'agriculture': 'Agriculture & Livestock',
            'crafts_art': 'Art, Crafts & Gifts',
            'other': 'General Retail / Commercial',
        }
        return cat_map.get(self.category, self.category.replace('_', ' ').title() if self.category else 'General Retail')

    @property
    def masked_bank_account(self):
        val = str(self.bank_account).strip()
        if len(val) == 10:
            return f"{val[:3]}****{val[-3:]}"
        return val

    @property
    def social_links_with_urls(self):
        """Returns social links mapped to validated clickable external web URLs and clean display handles."""
        if not self.social_links or not isinstance(self.social_links, dict):
            return []
        links = []
        for network, handle in self.social_links.items():
            handle_str = str(handle or '').strip()
            if not handle_str:
                continue
            
            clean_handle = handle_str
            if handle_str.startswith('http://') or handle_str.startswith('https://'):
                url = handle_str
                # Strip domain to extract username for display if a full URL was pasted
                try:
                    from urllib.parse import urlparse
                    parsed = urlparse(handle_str)
                    path_parts = [p for p in parsed.path.strip('/').split('/') if p]
                    if path_parts:
                        clean_handle = path_parts[-1]
                    else:
                        clean_handle = parsed.netloc
                except Exception:
                    clean_handle = handle_str
            else:
                clean_handle = handle_str.lstrip('@')
                if network == 'instagram':
                    url = f"https://instagram.com/{clean_handle}"
                elif network == 'tiktok':
                    url = f"https://tiktok.com/@{clean_handle}"
                elif network == 'facebook':
                    url = f"https://facebook.com/{clean_handle}"
                elif network == 'twitter':
                    url = f"https://x.com/{clean_handle}"
                elif network == 'threads':
                    url = f"https://threads.net/@{clean_handle}"
                elif network == 'youtube':
                    url = f"https://youtube.com/@{clean_handle}"
                elif network == 'linkedin':
                    url = f"https://linkedin.com/company/{clean_handle}"
                else:
                    url = f"https://{clean_handle}"

            # Format user handle display cleanly with @ prefix if not already present
            display_handle = clean_handle
            if not display_handle.startswith('@') and network in ('instagram', 'tiktok', 'twitter', 'threads', 'youtube'):
                display_handle = f"@{display_handle}"

            links.append({
                'network': network,
                'handle': display_handle,
                'url': url,
            })
        return links

    @property
    def masked_pending_bank_account(self):
        """Masks pending account: 617****995"""
        if not self.pending_bank_account or len(self.pending_bank_account) < 7:
            return self.pending_bank_account
        return f"{self.pending_bank_account[:3]}****{self.pending_bank_account[-3:]}"

    @property
    def cac_reg_number(self):
        """Backward-compatible alias for business or ID registration number."""
        return self.business_reg_number or self.id_number or ''

    @property
    def country(self):
        """Returns primary business, ID, or bank country of the merchant."""
        return (
            self.business_country
            or self.id_country
            or self.bank_country
            or getattr(self.user, 'country', 'NG')
            or 'NG'
        )

    @property
    def reg_identifier(self):
        """Returns the appropriate registration or government ID number for display."""
        if self.merchant_type in ('business', 'cac_business'):
            return self.business_reg_number or '—'
        return self.id_number or '—'






