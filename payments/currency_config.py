"""
ISO-4217 Currency Configuration for all 54 African countries supported by VerifyNG.
Used for indicative local-currency display only; NGN remains the base accounting
and Paystack settlement currency.
"""

from typing import Dict, Any, Optional

# Format: ISO-2 -> {code, symbol, decimals, position}
COUNTRY_CURRENCY_MAP: Dict[str, Dict[str, Any]] = {
    # West Africa (16)
    "NG": {"code": "NGN", "symbol": "₦", "decimals": 2, "position": "prefix"},
    "GH": {"code": "GHS", "symbol": "GH₵", "decimals": 2, "position": "prefix"},
    "BJ": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "CI": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "SN": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "BF": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "GW": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "ML": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "NE": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "TG": {"code": "XOF", "symbol": "CFA", "decimals": 0, "position": "suffix"},
    "CV": {"code": "CVE", "symbol": "Esc", "decimals": 2, "position": "suffix"},
    "GM": {"code": "GMD", "symbol": "D", "decimals": 2, "position": "prefix"},
    "GN": {"code": "GNF", "symbol": "FG", "decimals": 0, "position": "suffix"},
    "LR": {"code": "LRD", "symbol": "L$", "decimals": 2, "position": "prefix"},
    "MR": {"code": "MRU", "symbol": "UM", "decimals": 2, "position": "suffix"},
    "SL": {"code": "SLE", "symbol": "Le", "decimals": 2, "position": "prefix"},

    # East Africa & Indian Ocean (15)
    "KE": {"code": "KES", "symbol": "KSh", "decimals": 2, "position": "prefix"},
    "RW": {"code": "RWF", "symbol": "RF", "decimals": 0, "position": "prefix"},
    "UG": {"code": "UGX", "symbol": "USh", "decimals": 0, "position": "prefix"},
    "TZ": {"code": "TZS", "symbol": "TSh", "decimals": 2, "position": "prefix"},
    "ET": {"code": "ETB", "symbol": "Br", "decimals": 2, "position": "prefix"},
    "BI": {"code": "BIF", "symbol": "FBu", "decimals": 0, "position": "suffix"},
    "DJ": {"code": "DJF", "symbol": "Fdj", "decimals": 0, "position": "suffix"},
    "ER": {"code": "ERN", "symbol": "Nfk", "decimals": 2, "position": "prefix"},
    "SO": {"code": "SOS", "symbol": "Sh", "decimals": 2, "position": "prefix"},
    "SS": {"code": "SSP", "symbol": "SS£", "decimals": 2, "position": "prefix"},
    "SD": {"code": "SDG", "symbol": "SDG", "decimals": 2, "position": "prefix"},
    "SC": {"code": "SCR", "symbol": "SR", "decimals": 2, "position": "prefix"},
    "MU": {"code": "MUR", "symbol": "Rs", "decimals": 2, "position": "prefix"},
    "KM": {"code": "KMF", "symbol": "CF", "decimals": 0, "position": "suffix"},
    "MG": {"code": "MGA", "symbol": "Ar", "decimals": 2, "position": "prefix"},

    # Central Africa (8)
    "CM": {"code": "XAF", "symbol": "FCFA", "decimals": 0, "position": "suffix"},
    "CF": {"code": "XAF", "symbol": "FCFA", "decimals": 0, "position": "suffix"},
    "TD": {"code": "XAF", "symbol": "FCFA", "decimals": 0, "position": "suffix"},
    "CG": {"code": "XAF", "symbol": "FCFA", "decimals": 0, "position": "suffix"},
    "GQ": {"code": "XAF", "symbol": "FCFA", "decimals": 0, "position": "suffix"},
    "GA": {"code": "XAF", "symbol": "FCFA", "decimals": 0, "position": "suffix"},
    "CD": {"code": "CDF", "symbol": "FC", "decimals": 2, "position": "suffix"},
    "ST": {"code": "STN", "symbol": "Db", "decimals": 2, "position": "suffix"},

    # Southern Africa (10)
    "ZA": {"code": "ZAR", "symbol": "R", "decimals": 2, "position": "prefix"},
    "AO": {"code": "AOA", "symbol": "Kz", "decimals": 2, "position": "suffix"},
    "BW": {"code": "BWP", "symbol": "P", "decimals": 2, "position": "prefix"},
    "SZ": {"code": "SZL", "symbol": "E", "decimals": 2, "position": "prefix"},
    "LS": {"code": "LSL", "symbol": "L", "decimals": 2, "position": "prefix"},
    "MW": {"code": "MWK", "symbol": "MK", "decimals": 2, "position": "prefix"},
    "MZ": {"code": "MZN", "symbol": "MT", "decimals": 2, "position": "suffix"},
    "NA": {"code": "NAD", "symbol": "N$", "decimals": 2, "position": "prefix"},
    "ZM": {"code": "ZMW", "symbol": "ZK", "decimals": 2, "position": "prefix"},
    "ZW": {"code": "ZWG", "symbol": "ZiG", "decimals": 2, "position": "prefix"},

    # North Africa (5)
    "DZ": {"code": "DZD", "symbol": "DA", "decimals": 2, "position": "suffix"},
    "EG": {"code": "EGP", "symbol": "E£", "decimals": 2, "position": "prefix"},
    "LY": {"code": "LYD", "symbol": "LD", "decimals": 3, "position": "suffix"},
    "MA": {"code": "MAD", "symbol": "MAD", "decimals": 2, "position": "suffix"},
    "TN": {"code": "TND", "symbol": "DT", "decimals": 3, "position": "suffix"},
}

DEFAULT_CURRENCY_INFO = COUNTRY_CURRENCY_MAP["NG"]


def get_currency_for_country(country_code: Optional[str]) -> Dict[str, Any]:
    """Return ISO-4217 currency metadata for an ISO-2 country code, defaulting to NGN."""
    if not country_code:
        return DEFAULT_CURRENCY_INFO
    return COUNTRY_CURRENCY_MAP.get(country_code.strip().upper(), DEFAULT_CURRENCY_INFO)


CURRENCY_NAMES: Dict[str, str] = {
    "AOA": "Angolan Kwanza",
    "BIF": "Burundian Franc",
    "BWP": "Botswana Pula",
    "CDF": "Congolese Franc",
    "CVE": "Cape Verdean Escudo",
    "DJF": "Djiboutian Franc",
    "DZD": "Algerian Dinar",
    "EGP": "Egyptian Pound",
    "ERN": "Eritrean Nakfa",
    "ETB": "Ethiopian Birr",
    "GHS": "Ghanaian Cedi",
    "GMD": "Gambian Dalasi",
    "GNF": "Guinean Franc",
    "KES": "Kenyan Shilling",
    "KMF": "Comorian Franc",
    "LRD": "Liberian Dollar",
    "LSL": "Lesotho Loti",
    "LYD": "Libyan Dinar",
    "MAD": "Moroccan Dirham",
    "MGA": "Malagasy Ariary",
    "MRU": "Mauritanian Ouguiya",
    "MUR": "Mauritian Rupee",
    "MWK": "Malawian Kwacha",
    "MZN": "Mozambican Metical",
    "NAD": "Namibian Dollar",
    "NGN": "Nigerian Naira",
    "RWF": "Rwandan Franc",
    "SCR": "Seychellois Rupee",
    "SDG": "Sudanese Pound",
    "SLE": "Sierra Leonean Leone",
    "SOS": "Somali Shilling",
    "SSP": "South Sudanese Pound",
    "STN": "São Tomé and Príncipe Dobra",
    "SZL": "Swazi Lilangeni",
    "TND": "Tunisian Dinar",
    "TZS": "Tanzanian Shilling",
    "UGX": "Ugandan Shilling",
    "XAF": "Central African CFA Franc",
    "XOF": "West African CFA Franc",
    "ZAR": "South African Rand",
    "ZMW": "Zambian Kwacha",
    "ZWG": "Zimbabwe Gold",
}
