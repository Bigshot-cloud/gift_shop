from decimal import Decimal

from .models import SiteSetting
from .currency import get_currency_from_request
from cart.services import get_or_create_cart
from wishlist.models import Wishlist
from shop.models import Category
from config.analytics import ANALYTICS_SETTINGS


def global_site_settings(request):
    settings = SiteSetting.objects.order_by('-updated_at').first()
    if not settings:
        settings = SiteSetting.objects.create()

    return {
        'site_settings': settings,
    }


def analytics(request):
    """
    Add analytics configuration to all templates
    """
    return {
        'analytics': ANALYTICS_SETTINGS,
    }


def cart_and_wishlist_counts(request):
    cart = get_or_create_cart(request)
    wishlist_count = 0
    if request.user.is_authenticated:
        wishlist = Wishlist.objects.filter(user=request.user).first()
        wishlist_count = wishlist.products.count() if wishlist else 0
    return {
        'cart_count': cart.items.count(),
        'wishlist_count': wishlist_count,
    }


def category_list(request):
    categories = Category.objects.filter().order_by('name')
    return {
        'global_categories': categories,
    }


def currency(request):
    """
    Add currency information to all templates based on user's IP geolocation
    """
    currency_code = get_currency_from_request(request)
    currency_symbol = request.session.get('currency_symbol', '₵')
    currency_name = request.session.get('currency_name', 'Ghana Cedi')
    currency_rate = Decimal(request.session.get('currency_rate', '1.0'))
    base_currency = request.session.get('base_currency', 'GBP')
    base_currency_symbol = request.session.get('base_currency_symbol', '£')
    country_code = request.session.get('country_code', '')

    return {
        'currency_code': currency_code,
        'currency_symbol': currency_symbol,
        'currency_name': currency_name,
        'currency_rate': currency_rate,
        'base_currency': base_currency,
        'base_currency_symbol': base_currency_symbol,
        'country_code': country_code,
    }
