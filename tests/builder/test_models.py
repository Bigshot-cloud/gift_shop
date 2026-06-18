import pytest
from decimal import Decimal
from builder.models import HamperBuilder
from builder.services import (
    get_or_create_builder, add_item_to_builder, remove_item_from_builder,
    update_builder_basket, update_builder_ribbon, update_builder_message,
    calculate_builder_total, add_builder_to_cart
)
from conftest import HamperBuilderFactory, ProductFactory


@pytest.mark.django_db
class TestHamperBuilder:
    """Test HamperBuilder model."""

    def test_builder_creation(self, hamper_builder):
        """Test creating a hamper builder."""
        assert hamper_builder.basket_type in ['wicker', 'velvet', 'rustic']
        assert hamper_builder.ribbon in ['gold', 'blush', 'burgundy']

    def test_builder_str(self, hamper_builder):
        """Test builder string representation."""
        assert 'Hamper builder' in str(hamper_builder)

    def test_builder_item_count_empty(self, hamper_builder):
        """Test item count on empty builder."""
        assert hamper_builder.item_count == 0

    def test_builder_item_count_with_items(self, hamper_builder_with_items):
        """Test item count with items."""
        assert hamper_builder_with_items.item_count == 3

    def test_default_basket_type(self):
        """Test default basket type."""
        builder = HamperBuilderFactory()
        assert builder.basket_type == 'wicker'

    def test_default_ribbon(self):
        """Test default ribbon type."""
        builder = HamperBuilderFactory()
        assert builder.ribbon == 'gold'


@pytest.mark.django_db
class TestHamperBuilderServices:
    """Test HamperBuilder service functions."""

    def test_get_or_create_builder_authenticated(self, user):
        """Test get_or_create_builder for authenticated user."""
        from django.test import RequestFactory
        factory = RequestFactory()
        request = factory.get('/')
        request.user = user
        request.session = {}
        
        builder = get_or_create_builder(request)
        assert builder.user == user

    def test_get_or_create_builder_anonymous(self):
        """Test get_or_create_builder for anonymous user."""
        from django.test import RequestFactory
        from django.contrib.auth.models import AnonymousUser
        
        factory = RequestFactory()
        request = factory.get('/')
        request.user = AnonymousUser()
        
        # Create session
        from django.contrib.sessions.middleware import SessionMiddleware
        middleware = SessionMiddleware(lambda x: None)
        middleware.process_request(request)
        request.session.save()
        
        builder = get_or_create_builder(request)
        assert builder.session_key is not None

    def test_add_item_to_builder(self, hamper_builder, product):
        """Test adding item to builder."""
        result = add_item_to_builder(hamper_builder, product.id)
        assert result is True
        assert hamper_builder.selected_items.filter(id=product.id).exists()

    def test_add_item_duplicate(self, hamper_builder, product):
        """Test adding duplicate item returns False."""
        add_item_to_builder(hamper_builder, product.id)
        result = add_item_to_builder(hamper_builder, product.id)
        
        assert result is False

    def test_add_nonexistent_item(self, hamper_builder):
        """Test adding non-existent product."""
        result = add_item_to_builder(hamper_builder, 99999)
        assert result is False

    def test_remove_item_from_builder(self, hamper_builder_with_items):
        """Test removing item from builder."""
        product = hamper_builder_with_items.selected_items.first()
        remove_item_from_builder(hamper_builder_with_items, product.id)
        
        assert not hamper_builder_with_items.selected_items.filter(id=product.id).exists()

    def test_update_builder_basket(self, hamper_builder):
        """Test updating basket type."""
        update_builder_basket(hamper_builder, 'velvet')
        hamper_builder.refresh_from_db()
        
        assert hamper_builder.basket_type == 'velvet'

    def test_update_builder_ribbon(self, hamper_builder):
        """Test updating ribbon type."""
        update_builder_ribbon(hamper_builder, 'burgundy')
        hamper_builder.refresh_from_db()
        
        assert hamper_builder.ribbon == 'burgundy'

    def test_update_builder_message(self, hamper_builder):
        """Test updating custom message."""
        message = "Happy Birthday!"
        update_builder_message(hamper_builder, message)
        hamper_builder.refresh_from_db()
        
        assert hamper_builder.custom_message == message

    def test_calculate_builder_total_empty(self, hamper_builder):
        """Test total calculation with no items."""
        total = calculate_builder_total(hamper_builder)
        assert total == Decimal('0.00')

    def test_calculate_builder_total_with_items(self, hamper_builder, products):
        """Test total calculation with items."""
        for product in products[:2]:
            hamper_builder.selected_items.add(product)
        
        total = calculate_builder_total(hamper_builder)
        expected = Decimal('15.00') + sum(p.price for p in products[:2])
        
        assert total == expected

    def test_calculate_builder_total_different_baskets(self, hamper_builder, product):
        """Test total calculation with different basket types."""
        hamper_builder.selected_items.add(product)
        hamper_builder.basket_type = 'velvet'
        
        total = calculate_builder_total(hamper_builder)
        expected = Decimal('25.00') + product.price
        
        assert total == expected

    def test_add_builder_to_cart(self, hamper_builder_with_items, user_cart):
        """Test adding builder items to cart."""
        initial_builder_count = hamper_builder_with_items.item_count
        add_builder_to_cart(hamper_builder_with_items, user_cart)

        assert user_cart.items.count() == initial_builder_count
        assert hamper_builder_with_items.selected_items.count() == 0

    def test_calculate_builder_total_various_basket_prices(self):
        """Test total prices for all basket types."""
        builder = HamperBuilderFactory()
        product = ProductFactory(price=Decimal('10.00'))
        builder.selected_items.add(product)
        
        # Test wicker
        builder.basket_type = 'wicker'
        total = calculate_builder_total(builder)
        assert total == Decimal('25.00')
        
        # Test velvet
        builder.basket_type = 'velvet'
        total = calculate_builder_total(builder)
        assert total == Decimal('35.00')
        
        # Test rustic
        builder.basket_type = 'rustic'
        total = calculate_builder_total(builder)
        assert total == Decimal('30.00')
