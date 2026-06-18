import requests
from decimal import Decimal, InvalidOperation
from django.core.cache import cache

# Currency configuration based on country
BASE_CURRENCY = 'GBP'
BASE_CURRENCY_SYMBOL = '£'
EXCHANGE_RATE_API_URL = 'https://api.exchangerate.host/latest'

CURRENCY_MAP = {
    'GH': {'code': 'GHS', 'symbol': '₵', 'name': 'Ghana Cedi'},
    'US': {'code': 'USD', 'symbol': '$', 'name': 'US Dollar'},
    'GB': {'code': 'GBP', 'symbol': '£', 'name': 'British Pound'},
    'NG': {'code': 'NGN', 'symbol': '₦', 'name': 'Nigerian Naira'},
    'KE': {'code': 'KES', 'symbol': 'KSh', 'name': 'Kenyan Shilling'},
    'ZA': {'code': 'ZAR', 'symbol': 'R', 'name': 'South African Rand'},
    'CA': {'code': 'CAD', 'symbol': 'C$', 'name': 'Canadian Dollar'},
    'AU': {'code': 'AUD', 'symbol': 'A$', 'name': 'Australian Dollar'},
    'EU': {'code': 'EUR', 'symbol': '€', 'name': 'Euro'},
    'IN': {'code': 'INR', 'symbol': '₹', 'name': 'Indian Rupee'},
    'CN': {'code': 'CNY', 'symbol': '¥', 'name': 'Chinese Yuan'},
    'JP': {'code': 'JPY', 'symbol': '¥', 'name': 'Japanese Yen'},
    'DEFAULT': {'code': 'GHS', 'symbol': '₵', 'name': 'Ghana Cedi'},
}


def get_country_from_ip(ip_address):
    """
    Get country code from IP address using ip-api.com
    Returns country code like 'GH', 'US', etc.
    Defaults to 'GH' if lookup fails.
    """
    try:
        response = requests.get(
            f'http://ip-api.com/json/{ip_address}',
            timeout=3
        )
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                return data.get('countryCode', 'GH')
    except requests.RequestException:
        pass
    return 'GH'


def get_exchange_rate(target_currency, base_currency=BASE_CURRENCY):
    """Fetch the exchange rate between the base currency and the target currency."""
    if target_currency == base_currency:
        return Decimal('1.0')

    cache_key = f'exchange_rate_{base_currency}_{target_currency}'
    cached_rate = cache.get(cache_key)
    if cached_rate:
        try:
            return Decimal(str(cached_rate))
        except (InvalidOperation, TypeError, ValueError):
            pass

    try:
        response = requests.get(
            EXCHANGE_RATE_API_URL,
            params={'base': base_currency, 'symbols': target_currency},
            timeout=3,
        )
        if response.status_code == 200:
            data = response.json()
            rates = data.get('rates', {})
            rate = rates.get(target_currency)
            if rate:
                decimal_rate = Decimal(str(rate))
                cache.set(cache_key, str(decimal_rate), 86400)
                return decimal_rate
    except requests.RequestException:
        pass

    return Decimal('1.0')


def get_currency_for_country(country_code):
    """Get currency configuration for a country."""
    return CURRENCY_MAP.get(country_code, CURRENCY_MAP['DEFAULT'])


def get_currency_from_request(request):
    """
    Determine currency based on request IP address and store it in session.
    Caches the user's currency and exchange rate in session data.
    """
    if 'currency_code' in request.session and 'currency_rate' in request.session:
        return request.session['currency_code']

    ip = get_client_ip(request)
    country_code = get_country_from_ip(ip)
    currency = get_currency_for_country(country_code)
    currency_rate = get_exchange_rate(currency['code'], BASE_CURRENCY)

    request.session['currency_code'] = currency['code']
    request.session['currency_symbol'] = currency['symbol']
    request.session['currency_name'] = currency['name']
    request.session['currency_rate'] = str(currency_rate)
    request.session['base_currency'] = BASE_CURRENCY
    request.session['base_currency_symbol'] = BASE_CURRENCY_SYMBOL
    request.session['country_code'] = country_code

    return currency['code']


def get_client_ip(request):
    """
    Get client IP address from request.
    Handles proxied requests.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
