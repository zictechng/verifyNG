from django.conf import settings
from django.shortcuts import render
from django.utils import translation

class Friendly404Middleware:
    """
    Ensures that whenever any user visits an unknown or non-existent URL,
    they are presented with the clean, branded VerifyNG 404 page rather than
    raw Django debug codes, stack traces, or technical URL patterns in the browser.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code == 404:
            # Preserve API JSON error responses
            if request.path.startswith('/api/'):
                return response

            content_type = response.get('Content-Type', '')
            if 'text/html' in content_type:
                return render(request, '404.html', status=404)

        return response


# ISO 3166-1 alpha-2 country codes where French is an official or primary language
FRANCOPHONE_COUNTRIES = {
    # West & Central Africa
    "BJ", "BF", "BI", "CM", "CF", "TD", "KM", "CG", "CD", "CI",
    "DJ", "GQ", "GA", "GN", "MG", "ML", "NE", "RW", "SN", "SC", "TG",
    # Europe, North America & Caribbean
    "FR", "BE", "CH", "MC", "LU", "HT", "CA",
}


class CountryLanguageMiddleware:
    """
    Language detection priority:
    1. Manual selection (django_language cookie)
    2. Browser preference (Accept-Language header, if supported)
    3. Country-based fallback (FRANCOPHONE_COUNTRIES)
    4. Default language (English)
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def _has_supported_browser_language(self, request):
        accept_lang = request.META.get('HTTP_ACCEPT_LANGUAGE', '')
        if not accept_lang:
            return False
        for lang_entry in accept_lang.split(','):
            lang_code = lang_entry.split(';')[0].strip().lower()
            if not lang_code:
                continue
            try:
                translation.get_supported_language_variant(lang_code)
                return True
            except LookupError:
                continue
        return False

    def __call__(self, request):
        cookie_name = getattr(settings, 'LANGUAGE_COOKIE_NAME', 'django_language')
        user_explicit_lang = request.COOKIES.get(cookie_name)
        auto_activated_fr = False

        if not user_explicit_lang and not self._has_supported_browser_language(request):
            country_code = (
                request.META.get('HTTP_CF_IPCOUNTRY') or
                request.META.get('HTTP_X_COUNTRY_CODE') or
                request.META.get('HTTP_CLOUDFRONT_VIEWER_COUNTRY') or
                request.META.get('HTTP_X_VERCEL_IP_COUNTRY') or
                request.META.get('HTTP_X_APPENGINE_COUNTRY')
            )

            if country_code and country_code.strip().upper() in FRANCOPHONE_COUNTRIES:
                translation.activate('fr')
                request.LANGUAGE_CODE = 'fr'
                auto_activated_fr = True

        response = self.get_response(request)

        if auto_activated_fr and cookie_name not in response.cookies:
            response.set_cookie(
                cookie_name,
                'fr',
                max_age=365 * 24 * 60 * 60,
                samesite='Lax',
            )

        return response
