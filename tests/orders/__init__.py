import pytest
from decimal import Decimal
from orders.models import Order, OrderItem, DeliveryAddress
from conftest import OrderFactory, OrderItemFactory, DeliveryAddressFactory, ProductFactory


@pytest.mark.django_db
class TestDeliveryAddress:
    """Test DeliveryAddress model."""

    def test_delivery_address_creation(self, delivery_address):
        """Test creating a delivery address."""
        assert delivery_address.full_name is not None
        assert delivery_address.address is not None

    def test_delivery_address_str(self, delivery_address):
        """Test delivery address string representation."""
        result = str(delivery_address)
        assert delivery_address.full_name in result
        assert delivery_address.address in result


@pytest.mark.django_db
class TestOrder:
    """Test Order model."""

    def test_order_creation(self, order):
        """Test creating an order."""
        assert order.user is not None
        assert order.status in ['pending', 'processing', 'completed', 'cancelled']

    def test_order_str(self, order):
        """Test order string representation."""
        order.save()
        assert order.order_number in str(order)

    def test_order_number_generation(self, user, delivery_address):
        """Test order number is generated on first save."""
        order = OrderFactory(user=user, delivery_address=delivery_address)
        assert order.order_number.startswith('VV-')

    def test_order_total_calculation(self):
        """Test order total calculation."""
        order = OrderFactory(subtotal=Decimal('100.00'), delivery_fee=Decimal('10.00'))
        order.save()
        
        assert order.total == Decimal('110.00')

    def test_order_get_absolute_url(self, order):
        """Test order absolute URL."""
        url = order.get_absolute_url()
        assert str(order.pk) in url

    def test_order_default_status(self):
        """Test default order status."""
        order = OrderFactory()
        assert order.status == 'pending'

    def test_order_payment_status_choices(self):
        """Test payment status choices."""
        order = OrderFactory(payment_status='paid')
        assert order.payment_status == 'paid'


@pytest.mark.django_db
class TestOrderItem:
    """Test OrderItem model."""

    def test_order_item_creation(self, order, product):
        """Test creating an order item."""
        item = OrderItemFactory(order=order, product=product, quantity=2)
        assert item.quantity == 2

    def test_order_item_str(self):
        """Test order item string representation."""
        item = OrderItemFactory()
        assert str(item).startswith(str(item.quantity))

    def test_order_item_total_price(self):
        """Test order item total price calculation."""
        product = ProductFactory(price=Decimal('50.00'))
        item = OrderItemFactory(product=product, quantity=2, price=Decimal('50.00'))
        
        assert item.total_price == Decimal('100.00')


@pytest.mark.django_db
class TestOrderWorkflow:
    """Test Order workflow scenarios."""

    def test_order_status_transitions(self, order):
        """Test order status transitions."""
        assert order.status == 'pending'
        
        order.status = 'processing'
        order.save()
        assert order.status == 'processing'
        
        order.status = 'completed'
        order.save()
        assert order.status == 'completed'

    def test_order_with_multiple_items(self, order, product):
        """Test order with multiple items."""
        OrderItemFactory(order=order, product=product, quantity=2, price=product.price)
        OrderItemFactory(order=order, product=product, quantity=1, price=product.price)
        
        items = order.items.all()
        assert items.count() == 2

    def test_complete_order_flow(self, user, delivery_address, product):
        """Test complete order creation flow."""
        order = OrderFactory(
            user=user,
            delivery_address=delivery_address,
            subtotal=Decimal('100.00'),
            delivery_fee=Decimal('5.00')
        )
        
        OrderItemFactory(order=order, product=product, quantity=1, price=Decimal('50.00'))
        OrderItemFactory(order=order, product=product, quantity=1, price=Decimal('50.00'))
        
        order.status = 'processing'
        order.payment_status = 'paid'
        order.save()
        
        assert order.status == 'processing'
        assert order.payment_status == 'paid'
        assert order.total == Decimal('105.00')
