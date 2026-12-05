from core.models import SiteConfiguration


def site_configuration(request):
    """
    Injects 'site_config', 'site_settings', 'user_active_subscription',
    and 'user_free_quota' into all template contexts.
    Safely handles DB states without breaking unmigrated/test environments.
    """
    ctx = {
        'site_config': SiteConfiguration.get_solo()
    }

    try:
        from payments.models import SiteSettings
        ctx['site_settings'] = SiteSettings.get()
    except Exception:
        ctx['site_settings'] = None

    if hasattr(request, 'user') and request.user.is_authenticated:
        if not getattr(request.user, 'preferred_language', ''):
            try:
                from django.utils import translation
                from users.models import User
                active_lang = (translation.get_language() or 'en').split('-')[0].lower()
                initial_lang = 'fr' if active_lang == 'fr' else 'en'
                User.objects.filter(pk=request.user.pk, preferred_language='').update(
                    preferred_language=initial_lang
                )
                request.user.preferred_language = initial_lang
            except Exception:
                pass
        if request.user.is_staff or getattr(request.user, 'role', None) in ('moderator', 'officer'):
            try:
                from reports.models import EvidenceDossier
                ctx['pending_dossier_payments_count'] = EvidenceDossier.objects.filter(
                    payment_status='pending',
                    payment_method='manual_transfer'
                ).count()
            except Exception:
                ctx['pending_dossier_payments_count'] = 0

            try:
                from users.models import User, AlternativeVerificationSubmission
                from employer.models import EmployerProfile
                from payments.models import MerchantProfile
                gov_pending = User.objects.filter(id_verification_status='pending').count()
                alt_pending = AlternativeVerificationSubmission.objects.filter(status='pending').count()
                emp_pending = EmployerProfile.objects.filter(verification_status='pending').count()
                merch_pending = MerchantProfile.objects.filter(status='pending').count()
                ctx['pending_compliance_review_count'] = gov_pending + alt_pending + emp_pending + merch_pending
            except Exception:
                ctx['pending_compliance_review_count'] = 0

        try:
            from payments.services import get_active_subscription
            from payments.models import FreeUsageQuota
            ctx['user_active_subscription'] = get_active_subscription(request.user)
            ctx['user_free_quota'] = FreeUsageQuota.for_user(request.user)
        except Exception:
            ctx['user_active_subscription'] = None
            ctx['user_free_quota'] = None
    else:
        ctx['user_active_subscription'] = None
        ctx['user_free_quota'] = None

    # Display-only Pan-African country/currency resolution (manual cookie -> user.country -> GeoIP header -> NG)
    try:
        from payments.currency_config import COUNTRY_CURRENCY_MAP, get_currency_for_country
        manual_country = (request.COOKIES.get('vng_display_country') or '').strip().upper()
        user_country = ''
        if hasattr(request, 'user') and request.user.is_authenticated:
            user_country = (getattr(request.user, 'country', '') or '').strip().upper()
        header_country = (
            request.META.get('HTTP_CF_IPCOUNTRY')
            or request.META.get('HTTP_X_COUNTRY_CODE')
            or request.META.get('HTTP_CLOUDFRONT_VIEWER_COUNTRY')
            or ''
        ).strip().upper()

        display_country = 'NG'
        for candidate in (manual_country, user_country, header_country):
            if candidate in COUNTRY_CURRENCY_MAP:
                display_country = candidate
                break

        ctx['display_country'] = display_country
        ctx['display_currency'] = get_currency_for_country(display_country)

        try:
            from core.countries import AFRICAN_COUNTRIES
            country_names = dict(AFRICAN_COUNTRIES)
        except Exception:
            country_names = {}
        choices = []
        for cc, info in COUNTRY_CURRENCY_MAP.items():
            cname = country_names.get(cc, cc)
            choices.append((cc, f"{cname} ({info['code']} {info['symbol']})"))
        choices.sort(key=lambda x: (0 if x[0] == 'NG' else 1, x[1]))
        ctx['country_currency_choices'] = choices
    except Exception:
        ctx['display_country'] = 'NG'
        ctx['display_currency'] = {'code': 'NGN', 'symbol': '₦', 'decimals': 2, 'position': 'prefix'}

    return ctx
