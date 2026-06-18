"""
Context processors for the admin and main site
"""
from decimal import Decimal
from core.currency import get_currency_from_request


def currency_processor(request):
    """
    Add currency information to template context based on user's IP
    """
    currency_code = get_currency_from_request(request)
    currency_symbol = request.session.get('currency_symbol', '₵')
    currency_name = request.session.get('currency_name', 'Ghana Cedi')
    currency_rate = Decimal(request.session.get('currency_rate', '1.0'))
    base_currency = request.session.get('base_currency', 'GBP')
    base_currency_symbol = request.session.get('base_currency_symbol', '£')
    country_code = request.session.get('country_code', '')

    return {
        'currency': currency_code,
        'currency_code': currency_code,
        'currency_symbol': currency_symbol,
        'currency_name': currency_name,
        'currency_rate': currency_rate,
        'base_currency': base_currency,
        'base_currency_symbol': base_currency_symbol,
        'user_country': country_code,
    }
