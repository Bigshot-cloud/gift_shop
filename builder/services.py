from django.conf import settings
from decimal import Decimal
from .models import HamperBuilder


def get_or_create_builder(request):
    if request.user.is_authenticated:
        builder, created = HamperBuilder.objects.get_or_create(user=request.user)
        return builder

    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    builder, _ = HamperBuilder.objects.get_or_create(session_key=session_key)
    return builder


def add_item_to_builder(builder, product_id):
    from shop.models import Product
    product = Product.objects.filter(pk=product_id).first()
    if product and not builder.selected_items.filter(id=product_id).exists():
        builder.selected_items.add(product)
        builder.save()
        return True
    return False


def remove_item_from_builder(builder, product_id):
    builder.selected_items.remove(product_id)
    builder.save()


def update_builder_basket(builder, basket_type):
    builder.basket_type = basket_type
    builder.save()


def update_builder_ribbon(builder, ribbon):
    builder.ribbon = ribbon
    builder.save()


def update_builder_message(builder, message):
    builder.custom_message = message
    builder.save()


def calculate_builder_total(builder):
    basket_prices = {
        'wicker': 15.00,
        'velvet': 25.00,
        'rustic': 20.00,
    }
    # Only add basket price if there are items selected
    item_count = builder.selected_items.count()
    total = Decimal('0.00')

    if item_count > 0:
        total = Decimal(str(basket_prices.get(builder.basket_type, 15.00)))

    for item in builder.selected_items.all():
        total += item.price

    builder.total_price = total
    builder.save()
    return total


def add_builder_to_cart(builder, cart):
    from cart.services import add_product
    # Create a custom product or use a placeholder
    # For now, we'll add items individually
    for item in builder.selected_items.all():
        add_product(cart, item.id, 1)
    # Reset builder
    builder.selected_items.clear()
    builder.save()