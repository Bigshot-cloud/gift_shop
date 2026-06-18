"""
Geolocation and currency detection utilities
"""
from functools import lru_cache
import requests
from django.core.cache import cache


# Country code to currency mapping
COUNTRY_CURRENCY_MAP = {
    'GH': 'GHS',  # Ghana
    'NG': 'NGN',  # Nigeria
    'KE': 'KES',  # Kenya
    'UG': 'UGX',  # Uganda
    'ZA': 'ZAR',  # South Africa
    'TZ': 'TZS',  # Tanzania
    'GB': 'GBP',  # United Kingdom
    'US': 'USD',  # United States
    'CA': 'CAD',  # Canada
    'AU': 'AUD',  # Australia
    'EU': 'EUR',  # Europe
    'IN': 'INR',  # India
    'CN': 'CNY',  # China
    'JP': 'JPY',  # Japan
    'XX': 'GHS',  # Default to GHS for unknown
}

CURRENCY_SYMBOLS = {
    'GHS': '₵',
    'NGN': '₦',
    'KES': 'KSh',
    'UGX': 'USh',
    'ZAR': 'R',
    'TZS': 'TSh',
    'GBP': '£',
    'USD': '$',
    'CAD': 'C$',
    'AUD': 'A$',
    'EUR': '€',
    'INR': '₹',
    'CNY': '¥',
    'JPY': '¥',
}


def get_client_ip(request):
    """Get client's IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_country_from_ip(ip_address):
    """
    Detect country code from IP address using free IP geolocation service
    Uses ip-api.com which provides free geolocation
    """
    cache_key = f'geo_country_{ip_address}'
    cached_country = cache.get(cache_key)
    
    if cached_country:
        return cached_country
    
    try:
        # Using ip-api.com which is free for non-commercial use
        response = requests.get(
            f'http://ip-api.com/json/{ip_address}',
            timeout=2,
            params={'fields': 'countryCode'}
        )
        
        if response.status_code == 200:
            data = response.json()
            country_code = data.get('countryCode', 'XX')
            # Cache for 7 days (604800 seconds)
            cache.set(cache_key, country_code, 604800)
            return country_code
    except (requests.RequestException, ValueError):
        pass
    
    return 'XX'  # Default fallback


def get_currency_from_ip(request):
    """
    Get currency code and symbol based on user's IP address
    Returns: {
        'code': 'GHS',
        'symbol': '₵',
        'country': 'GH'
    }
    """
    ip_address = get_client_ip(request)
    country_code = get_country_from_ip(ip_address)
    currency_code = COUNTRY_CURRENCY_MAP.get(country_code, 'GHS')
    currency_symbol = CURRENCY_SYMBOLS.get(currency_code, '₵')
    
    return {
        'code': currency_code,
        'symbol': currency_symbol,
        'country': country_code,
    }
