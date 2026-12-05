from django import template
from django.utils.translation import gettext as _

from payments.currency_service import convert_ngn_to_indicative_local

register = template.Library()


@register.filter(name='indicative_local_price')
def indicative_local_price(amount_ngn, country_code='NG'):
    """
    Returns an indicative local-currency string (e.g. '≈ 1,000 CFA (indicative)')
    for non-NG countries when a fresh exchange rate exists, or '' otherwise.
    """
    converted = convert_ngn_to_indicative_local(amount_ngn, country_code)
    if not converted:
        return ''
    return _("≈ %(amount)s (indicative)") % {'amount': converted['formatted']}


@register.filter(name='local_formatted_price')
def local_formatted_price(amount_ngn, country_code='NG'):
    """
    Returns just the formatted local-currency amount (e.g. '1,000 CFA')
    for non-NG countries when a fresh exchange rate exists, or '' otherwise.
    """
    converted = convert_ngn_to_indicative_local(amount_ngn, country_code)
    if not converted:
        return ''
    return converted['formatted']


@register.filter(name='auto_tr')
def auto_tr(text):
    """Translate dynamic database text into the active language with caching."""
    if not text:
        return text
    from django.utils.translation import get_language
    from payments.models import _auto_translate_text
    return _auto_translate_text(str(text), get_language() or 'en')
