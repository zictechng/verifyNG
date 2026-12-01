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
