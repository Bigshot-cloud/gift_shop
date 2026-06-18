import pytest
from django.core.exceptions import ValidationError
from decimal import Decimal
from cart.models import Cart, CartItem
from cart.services import (
    get_or_create_cart, add_product, update_item, remove_item
)
from conftest import CartFactory, CartItemFactory, ProductFactory, UserFactory


@pytest.mark.django_db
class TestCart:
    """Test Cart model."""

    def test_cart_creation(self, cart):
        """Test creating a cart."""
        assert cart is not None
        assert cart.active is True

    def test_cart_str_with_user(self, user):
        """Test cart string representation with user."""
        from conftest import CartFactory
        cart = CartFactory(user=user)
        assert user.username in str(cart)

    def test_cart_str_with_session(self):
        """Test cart string representation with session."""
        cart = CartFactory(session_key='test-session')
        assert 'test-session' in str(cart)

    def test_cart_subtotal_empty(self, cart):
        """Test subtotal of empty cart."""
        assert cart.subtotal == 0

    def test_cart_subtotal_with_items(self, cart_with_items, product):
        """Test subtotal calculation."""
        expected = product.price * 2
        assert cart_with_items.subtotal == expected


@pytest.mark.django_db
class TestCartItem:
    """Test CartItem model."""

    def test_cart_item_creation(self):
        """Test creating a cart item."""
        cart = CartFactory()
        product = ProductFactory()
        item = CartItemFactory(cart=cart, product=product, quantity=3)
        
        assert item.quantity == 3
        assert item.product == product

    def test_cart_item_str(self):
        """Test cart item string representation."""
        item = CartItemFactory()
        assert str(item).startswith(str(item.quantity))

    def test_cart_item_total_price(self):
        """Test cart item total price calculation."""
        product = ProductFactory(price=Decimal('10.00'))
        item = CartItemFactory(product=product, quantity=3)
        
        assert item.total_price == Decimal('30.00')

    def test_cart_item_with_sale_price(self):
        """Test cart item total price with sale price."""
        product = ProductFactory(price=Decimal('20.00'), sale_price=Decimal('15.00'))
        item = CartItemFactory(product=product, quantity=2)
        
        assert item.total_price == Decimal('30.00')

    def test_unique_together_constraint(self, cart, product):
        """Test unique together constraint on cart and product."""
        CartItemFactory(cart=cart, product=product)
        
        with pytest.raises(Exception):  # IntegrityError
            CartItemFactory(cart=cart, product=product)


@pytest.mark.django_db
class TestCartServices:
    """Test Cart service functions."""

    def test_get_or_create_cart_authenticated(self, user):
        """Test get_or_create_cart for authenticated user."""
        from django.test import Client
        client = Client()
        client.force_login(user)
        request = client.get('/').wsgi_request

        cart = get_or_create_cart(request)
        assert cart.user == user

    def test_get_or_create_cart_anonymous(self):
        """Test get_or_create_cart for anonymous user."""
        from django.test import Client
        client = Client()
        request = client.get('/').wsgi_request
        request.session.create()
        
        cart = get_or_create_cart(request)
        assert cart.session_key is not None

    def test_add_product_success(self, cart, product):
        """Test adding product to cart."""
        product.stock = 10
        product.save()
        
        item = add_product(cart, product.id, quantity=2)
        assert item.quantity == 2

    def test_add_product_out_of_stock(self, cart, product):
        """Test adding out of stock product."""
        product.stock = 0
        product.save()
        
        with pytest.raises(ValidationError):
            add_product(cart, product.id)

    def test_add_product_exceeds_stock(self, cart, product):
        """Test adding more than available stock."""
        product.stock = 5
        product.save()
        
        with pytest.raises(ValidationError):
            add_product(cart, product.id, quantity=10)

    def test_add_product_not_found(self, cart):
        """Test adding non-existent product."""
        with pytest.raises(ValidationError):
            add_product(cart, 99999)

    def test_update_item_quantity(self, cart, product):
        """Test updating cart item quantity."""
        product.stock = 20
        product.save()
        
        add_product(cart, product.id, quantity=2)
        item = update_item(cart, product.id, quantity=5)
        
        assert item.quantity == 5

    def test_update_item_remove_when_zero(self, cart, product):
        """Test removing item when quantity is 0."""
        add_product(cart, product.id, quantity=1)
        result = update_item(cart, product.id, quantity=0)
        
        assert result is None
        assert not CartItem.objects.filter(cart=cart, product=product).exists()

    def test_update_item_exceeds_stock(self, cart, product):
        """Test updating to quantity exceeding stock."""
        product.stock = 5
        product.save()
        
        add_product(cart, product.id, quantity=2)
        
        with pytest.raises(ValidationError):
            update_item(cart, product.id, quantity=10)

    def test_remove_item(self, cart, product):
        """Test removing item from cart."""
        add_product(cart, product.id, quantity=1)
        remove_item(cart, product.id)
        
        assert not CartItem.objects.filter(cart=cart, product=product).exists()
