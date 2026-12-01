"""
Indicative Pan-African Currency Conversion Service (Phase 1: Display-Only).
Uses Decimal arithmetic and ISO-4217 decimal precision.
Never displays missing or outdated exchange rates; falls back to None (NGN).
"""

from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Optional, Dict, Any

from django.core.cache import cache

from payments.currency_config import get_currency_for_country
from payments.models import ExchangeRate

FX_CACHE_TTL = 3600  # 1 hour


def get_fresh_exchange_rate(target_currency: str, max_age_hours: int = 24) -> Optional[Decimal]:
    """
    Return fresh NGN -> target_currency rate as Decimal, or None if missing/outdated.
    """
    code = (target_currency or '').strip().upper()
    if not code or code == 'NGN':
        return None

    cache_key = f"vng_fx_rate:NGN:{code}"
    cached = cache.get(cache_key)
    if cached is not None:
        return None if cached == '__NONE__' else Decimal(str(cached))

    rate_obj = ExchangeRate.objects.filter(base_currency='NGN', target_currency=code).first()
    if not rate_obj or not rate_obj.is_fresh(max_age_hours=max_age_hours) or rate_obj.rate <= 0:
        cache.set(cache_key, '__NONE__', timeout=300)
        return None

    cache.set(cache_key, str(rate_obj.rate), timeout=FX_CACHE_TTL)
    return rate_obj.rate


def format_iso_currency(amount: Decimal, currency_info: Dict[str, Any]) -> str:
    """Format Decimal amount using ISO-4217 decimal places and symbol placement."""
    decimals = int(currency_info.get('decimals', 2))
    quant = Decimal('1') if decimals == 0 else Decimal(10) ** (-decimals)
    rounded = amount.quantize(quant, rounding=ROUND_HALF_UP)
    formatted_num = f"{rounded:,.{decimals}f}"
    symbol = currency_info.get('symbol', currency_info.get('code', ''))
    if currency_info.get('position') == 'suffix':
        return f"{formatted_num} {symbol}"
    return f"{symbol}{formatted_num}"


def convert_ngn_to_indicative_local(amount_ngn, country_code: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Convert an NGN amount to an indicative local-currency display dict.
    Returns None for Nigeria ('NG') or when no fresh exchange rate is available.
    """
    if not country_code or country_code.strip().upper() == 'NG':
        return None

    currency_info = get_currency_for_country(country_code)
    target_code = currency_info['code']
    if target_code == 'NGN':
        return None

    rate = get_fresh_exchange_rate(target_code)
    if rate is None:
        return None

    try:
        base_amount = Decimal(str(amount_ngn))
    except (InvalidOperation, TypeError, ValueError):
        return None

    local_amount = base_amount * rate
    return {
        'currency_code': target_code,
        'symbol': currency_info['symbol'],
        'amount': local_amount,
        'formatted': format_iso_currency(local_amount, currency_info),
    }
