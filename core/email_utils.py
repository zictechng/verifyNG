"""
core/email_utils.py
-------------------
Central email rendering utility for VerifyNG.

Every outbound email goes through render_email() so that:
  - site_name, support_email, base_url, social links are always pulled from
    SiteConfiguration — editable in admin, zero hardcoding.
  - All emails use the shared templates/emails/ layout system.
  - Callers only provide what is specific to their individual email.

Usage
-----
    from core.email_utils import render_email
    from notifications.tasks import send_broadcast_email_task

    html, text = render_email('password_changed', {
        'user_name': 'Emeka',
        'changed_at': '11 Oct 2026, 09:14 AM',
    })
    send_broadcast_email_task.delay(
        to_email='emeka@example.com',
        subject='Your password has been changed',
        html_body=html,
        text_body=text,
    )

Adding a new email type
-----------------------
1. Add an entry to EMAIL_TEMPLATES below.
2. Create templates/emails/<your_key>.html extending emails/base_email.html.
Done — the new type is immediately available everywhere.
"""

import logging

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.html import strip_tags

from core.models import SiteConfiguration

logger = logging.getLogger(__name__)

SUPPORTED_EMAIL_LANGUAGES = ('en', 'fr')


def resolve_email_language(recipient=None, recipient_email: str | None = None, explicit_language: str | None = None) -> str:
    """
    Resolve the recipient's email language ('en' or 'fr').
    Priority:
      1. explicit_language if supported
      2. recipient.preferred_language if supported
      3. User lookup by recipient_email if supported
      4. Default 'en'
    """
    if explicit_language:
        norm = str(explicit_language).strip().lower().split('-')[0]
        if norm in SUPPORTED_EMAIL_LANGUAGES:
            return norm

    if recipient is not None:
        pref = (getattr(recipient, 'preferred_language', '') or '').strip().lower().split('-')[0]
        if pref in SUPPORTED_EMAIL_LANGUAGES:
            return pref

    if recipient_email:
        try:
            from users.models import User
            pref = (
                User.objects.filter(email__iexact=recipient_email)
                .values_list('preferred_language', flat=True)
                .first()
                or ''
            )
            norm = pref.strip().lower().split('-')[0]
            if norm in SUPPORTED_EMAIL_LANGUAGES:
                return norm
        except Exception:
            pass

    return 'en'


DYNAMIC_EMAIL_TEXT_KEYS = (
    'report_title',
    'subject_line',
    'subject',
    'heading',
    'cta_label',
    'reason',
    'summary',
    'moderation_notes',
    'resolution_notes',
    'message_content',
    'scope_display',
    'outcome_display',
    'category_display',
    'category',
    'account_context',
    'action',
    'role_display',
    'status_display',
    'status_heading',
    'status_message',
)


def translate_dynamic_text(text: str, target_lang: str = 'fr') -> str:
    """
    Translate dynamic free-text fields (e.g. user-submitted subjects, titles,
    reasons, summaries) when rendering emails in French.
    Never alters reference numbers, URLs, or emails, and falls back to the
    original text on any network/timeout error.
    """
    if not text or not isinstance(text, str):
        return text
    norm_lang = (target_lang or 'en').strip().lower().split('-')[0]
    if norm_lang != 'fr':
        return text

    stripped = text.strip()
    if not stripped or stripped.startswith(('http://', 'https://', 'VNG-', 'CERT-')):
        return text

    # 1. Check compiled gettext catalogue first
    from django.utils.translation import gettext as _
    with translation.override('fr'):
        catalog_hit = _(stripped)
    if catalog_hit != stripped:
        return catalog_hit

    # 2. Check cache
    import hashlib
    from django.core.cache import cache
    cache_key = f"vng_dyn_tr:fr:{hashlib.sha256(stripped.encode('utf-8')).hexdigest()}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    # 3. Translate via Google Translate public endpoint with short timeout
    try:
        import requests
        resp = requests.get(
            'https://translate.googleapis.com/translate_a/single',
            params={'client': 'gtx', 'sl': 'auto', 'tl': 'fr', 'dt': 't', 'q': stripped},
            timeout=3,
        )
        if resp.status_code == 200:
            data = resp.json()
            translated = ''.join(seg[0] for seg in (data[0] or []) if seg and seg[0]).strip()
            if translated:
                cache.set(cache_key, translated, timeout=86400 * 7)
                return translated
    except Exception as exc:
        logger.debug("Dynamic email text translation skipped: %s", exc)

    return text

# Maps logical email type → template path under templates/
EMAIL_TEMPLATES: dict[str, str] = {
    'welcome':               'emails/welcome.html',
    'otp_verification':      'emails/otp_email.html',
    'password_reset':        'emails/password_reset.html',
    'password_changed':      'emails/password_changed.html',
    'report_submitted':      'emails/report_submitted.html',
    'report_status_update':  'emails/report_status_update.html',
    'dispute_opened':        'emails/dispute_opened.html',
    'dispute_resolved':      'emails/dispute_resolved.html',
    'verification_received': 'emails/verification_received.html',
    'verification_complete': 'emails/verification_complete.html',
    'verification_declined': 'emails/verification_declined.html',
    'account_suspended':     'emails/account_suspended.html',
    'generic_notification':  'emails/generic_notification.html',
    'support_inquiry':       'emails/support_inquiry.html',
    'misconduct_receipt':    'emails/misconduct_report_receipt.html',
    'misconduct_notice':     'emails/staff_misconduct_notice.html',
    'fraud_allegation_notice': 'emails/fraud_allegation_notice.html',
}


from core.site_utils import get_dynamic_base_url


def render_email(email_type: str, context: dict, request=None, language: str | None = None) -> tuple[str, str]:
    """
    Render an email template and return (html_body, text_body).

    SiteConfiguration fields are injected automatically so every template
    has access to {{ site_name }}, {{ support_email }}, {{ site_url }},
    {{ twitter_url }}, {{ youtube_url }}, etc. Caller-supplied context
    values take precedence.

    Args:
        email_type: Key from EMAIL_TEMPLATES.
        context:    Variables specific to this individual email.

    Returns:
        (html_body, text_body) — text_body is derived by stripping HTML.

    Raises:
        ValueError: If email_type is not in EMAIL_TEMPLATES.
    """
    if email_type not in EMAIL_TEMPLATES:
        valid = ', '.join(sorted(EMAIL_TEMPLATES))
        raise ValueError(
            f"Unknown email type '{email_type}'. Valid types: {valid}"
        )

    try:
        config = SiteConfiguration.get_solo()
    except Exception as exc:
        logger.warning("SiteConfiguration lookup failed in render_email: %s", exc)
        config = None

    site_url = get_dynamic_base_url()

    # Build absolute logo URL for email clients (emails must use absolute URLs)
    logo_url = ''
    if config and config.logo:
        logo_name = config.logo.name
        if logo_name.startswith('http'):
            logo_url = logo_name
        else:
            logo_url = f"{site_url}/media/{logo_name}"

    site_context: dict = {
        'site_config':     config,
        'site_name':       getattr(config, 'site_name', '') or getattr(settings, 'SITE_NAME', 'VerifyNG'),
        'site_tagline':    getattr(config, 'site_tagline', '') or 'Public Trust & Verification Platform',
        'primary_color':   getattr(config, 'primary_color', None) or '#2457D6',
        'primary_hover':   '#1a44ab',
        'primary_light':   '#EAF1FF',
        'btn_bg':          '#EAF6FC',
        'btn_border':      '#BCDFF4',
        'btn_text':        '#011B33',
        'btn_hover_bg':    '#D6EDFA',
        'btn_hover_border':'#98CFEE',
        'site_url':        site_url,
        'logo_url':        logo_url,
        'support_email':   getattr(config, 'support_email', '') or getattr(settings, 'SUPPORT_EMAIL', getattr(settings, 'DEFAULT_FROM_EMAIL', 'support@localhost')),
        'company_address': getattr(config, 'company_address', '') or '',
        'company_reg':     getattr(config, 'company_reg_number', '') or '',
        'twitter_url':     getattr(config, 'twitter_url', '') or '',
        'facebook_url':    getattr(config, 'facebook_url', '') or '',
        'instagram_url':   getattr(config, 'instagram_url', '') or '',
        'linkedin_url':    getattr(config, 'linkedin_url', '') or '',
        'youtube_url':     getattr(config, 'youtube_url', '') or '',
        'whatsapp_number': getattr(config, 'whatsapp_number', '') or '',
    }

    full_context = {**site_context, **context}

    resolved_lang = resolve_email_language(
        recipient=context.get('recipient') or context.get('user'),
        explicit_language=language or (translation.get_language() if not language else None),
    )

    if resolved_lang == 'fr':
        for key in DYNAMIC_EMAIL_TEXT_KEYS:
            val = full_context.get(key)
            if isinstance(val, str) and val.strip():
                full_context[key] = translate_dynamic_text(val, target_lang='fr')

    template_path = EMAIL_TEMPLATES[email_type]
    with translation.override(resolved_lang):
        html_body = render_to_string(template_path, full_context)
        text_body = strip_tags(html_body).strip()

    logger.debug(
        "render_email: type=%s template=%s context_keys=%s",
        email_type,
        template_path,
        list(context.keys()),
    )

    return html_body, text_body
