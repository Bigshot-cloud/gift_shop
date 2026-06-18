from django.conf import settings
from .models import Cart, CartItem
from shop.models import Product
from core.models import Coupon


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user, active=True)
        if created and request.session.session_key:
            cart.session_key = request.session.session_key
            cart.save()
        return cart

    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, active=True)
    return cart


from django.core.exceptions import ValidationError


def add_product(cart, product_id, quantity=1):
    product = Product.objects.filter(pk=product_id).first()
    if not product:
        raise ValidationError("Product not found")

    # Check stock availability
    if not product.is_in_stock:
        raise ValidationError("Product is out of stock")

    if quantity > product.stock:
        raise ValidationError(f"Only {product.stock} items available in stock")

    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        new_quantity = cart_item.quantity + quantity
        if new_quantity > product.stock:
            raise ValidationError(f"Cannot add {quantity} items. Only {product.stock - cart_item.quantity} more available")
        cart_item.quantity = new_quantity
    else:
        cart_item.quantity = quantity

    cart_item.save()
    return cart_item


def update_item(cart, product_id, quantity):
    item = CartItem.objects.filter(cart=cart, product_id=product_id).select_related('product').first()
    if not item:
        raise ValidationError("Cart item not found")

    if quantity < 1:
        item.delete()
        return None

    # Check stock availability
    if quantity > item.product.stock:
        raise ValidationError(f"Only {item.product.stock} items available in stock")

    item.quantity = quantity
    item.save()
    return item


def remove_item(cart, product_id):
    CartItem.objects.filter(cart=cart, product_id=product_id).delete()


def apply_coupon_to_cart(cart, coupon_code):
    """Apply a coupon to the cart"""
    try:
        coupon = Coupon.objects.get(code=coupon_code.upper(), is_active=True)
    except Coupon.DoesNotExist:
        raise ValidationError("Invalid coupon code")

    # Validate coupon
    is_valid, message = coupon.is_valid(cart.user, cart.subtotal)
    if not is_valid:
        raise ValidationError(message)

    # Apply coupon to cart
    cart.coupon = coupon
    cart.save()
    return coupon


def remove_coupon_from_cart(cart):
    """Remove coupon from cart"""
    cart.coupon = None
    cart.save()
