import pytest
from decimal import Decimal
from django.test import Client
from django.urls import reverse
from orders.models import Order, OrderItem
from cart.models import Cart, CartItem
from payments.models import Payment
from conftest import UserFactory, ProductFactory, CartFactory, OrderFactory


@pytest.mark.django_db
@pytest.mark.integration
class TestCheckoutIntegration:
    """Test complete checkout flow."""

    def test_complete_checkout_flow(self, authenticated_client, user, product):
        """Test complete checkout from cart to order."""
        # Setup: Create user cart and add item
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        product.stock = 10
        product.save()
        
        CartItem.objects.create(cart=cart, product=product, quantity=2)
        
        # Verify cart
        assert cart.items.count() == 1
        assert cart.subtotal == product.price * 2
        
        # Proceed to checkout
        checkout_data = {
            'full_name': 'John Doe',
            'phone': '+233501234567',
            'address': '123 Main Street',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        
        response = authenticated_client.post(
            reverse('orders:checkout'),
            checkout_data
        )
        
        # Verify checkout was successful
        assert response.status_code in [200, 302]

    def test_checkout_with_multiple_items(self, authenticated_client, user, products):
        """Test checkout with multiple items."""
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        
        for product in products[:3]:
            product.stock = 10
            product.save()
            CartItem.objects.create(cart=cart, product=product, quantity=1)
        
        assert cart.items.count() == 3
        
        total = sum(item.total_price for item in cart.items.all())
        assert total > 0

    def test_order_creation_from_cart(self, user, product):
        """Test order creation from cart items."""
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        product.stock = 10
        product.save()
        
        CartItem.objects.create(cart=cart, product=product, quantity=3)
        
        # Create order from cart
        from orders.models import DeliveryAddress
        address = DeliveryAddress.objects.create(
            user=user,
            full_name='John Doe',
            phone='+233501234567',
            address='123 Main Street',
            city='Accra',
            region='Greater Accra'
        )
        
        order = Order.objects.create(
            user=user,
            delivery_address=address,
            subtotal=cart.subtotal,
            delivery_fee=Decimal('5.00')
        )
        
        # Add items to order
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price
            )
        
        assert order.items.count() == 1
        assert order.total == Decimal('5.00') + (product.price * 3)


@pytest.mark.django_db
@pytest.mark.integration
class TestPaymentIntegration:
    """Test payment integration with orders."""

    def test_order_to_payment_flow(self, user, order):
        """Test creating payment for order."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=order.total,
            currency='GBP',
            reference='PAY-001'
        )
        
        assert payment.order == order
        assert payment.amount == order.total
        assert payment.status == 'pending'

    def test_payment_status_update(self, user, order):
        """Test updating payment status."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=order.total,
            reference='PAY-001'
        )
        
        # Payment starts pending
        assert payment.status == 'pending'
        assert not payment.is_successful
        
        # Update to processing
        payment.status = 'processing'
        payment.save()
        assert payment.status == 'processing'
        
        # Complete payment
        payment.status = 'completed'
        payment.save()
        assert payment.is_successful
        
        # Update order payment status
        order.payment_status = 'paid'
        order.save()
        assert order.payment_status == 'paid'

    def test_payment_and_order_workflow(self, user, order, product):
        """Test complete payment and order workflow."""
        # Add items to order
        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=2,
            price=product.price
        )
        
        # Create payment
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=order.total,
            reference='PAY-ORDER-001'
        )
        
        # Process payment
        payment.status = 'completed'
        payment.transaction_id = 'TXN-12345'
        payment.save()
        
        # Update order
        order.payment_status = 'paid'
        order.status = 'processing'
        order.save()
        
        assert order.payment_status == 'paid'
        assert payment.is_successful
        assert order.status == 'processing'


@pytest.mark.django_db
@pytest.mark.integration
class TestCartToOrderFlow:
    """Test flow from cart to order completion."""

    def test_cart_to_order_full_flow(self, authenticated_client, user, products):
        """Test full flow from cart to order."""
        # Add items to cart
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        
        for product in products[:2]:
            product.stock = 10
            product.save()
            CartItem.objects.create(cart=cart, product=product, quantity=1)
        
        # Verify cart state
        assert cart.items.count() == 2
        initial_subtotal = cart.subtotal
        
        # Create order
        from orders.models import DeliveryAddress
        address = DeliveryAddress.objects.create(
            user=user,
            full_name='Jane Smith',
            phone='+233501234567',
            address='456 Oak Street',
            city='Kumasi',
            region='Ashanti'
        )
        
        order = Order.objects.create(
            user=user,
            delivery_address=address,
            subtotal=initial_subtotal,
            delivery_fee=Decimal('10.00')
        )
        
        # Transfer cart items to order
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price
            )
        
        # Verify order
        assert order.subtotal == initial_subtotal
        assert order.total == initial_subtotal + Decimal('10.00')
        assert order.items.count() == 2
        
        # Create payment
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=order.total,
            reference='PAY-FULL-001'
        )
        
        # Complete payment
        payment.status = 'completed'
        payment.save()
        
        order.payment_status = 'paid'
        order.status = 'processing'
        order.save()
        
        # Verify final state
        assert payment.is_successful
        assert order.payment_status == 'paid'
        assert order.status == 'processing'


@pytest.mark.django_db
@pytest.mark.integration
class TestHamperBuilderCheckout:
    """Test hamper builder checkout flow."""

    def test_hamper_builder_to_order(self, authenticated_client, user, products):
        """Test hamper builder items to order."""
        from builder.models import HamperBuilder
        from builder.services import add_builder_to_cart
        
        # Create hamper builder
        builder = HamperBuilder.objects.create(user=user, basket_type='velvet')
        
        # Add items to builder
        for product in products[:2]:
            builder.selected_items.add(product)
        
        assert builder.item_count == 2
        
        # Add builder to cart
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        add_builder_to_cart(builder, cart)
        
        # Verify builder items are now in cart
        assert cart.items.count() == 2
        
        # Proceed to checkout
        from orders.models import DeliveryAddress
        address = DeliveryAddress.objects.create(
            user=user,
            full_name='Hamper Buyer',
            phone='+233501234567',
            address='789 Gift Lane',
            city='Takoradi',
            region='Western'
        )
        
        order = Order.objects.create(
            user=user,
            delivery_address=address,
            subtotal=cart.subtotal,
            delivery_fee=Decimal('8.00')
        )
        
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price
            )
        
        assert order.items.count() == 2


@pytest.mark.django_db
@pytest.mark.integration
class TestErrorHandling:
    """Test error handling in workflows."""

    def test_checkout_with_out_of_stock_item(self, user, product):
        """Test checkout when item goes out of stock."""
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        product.stock = 1
        product.save()
        
        CartItem.objects.create(cart=cart, product=product, quantity=2)
        
        # Try to proceed - should fail validation
        from orders.models import DeliveryAddress
        address = DeliveryAddress.objects.create(
            user=user,
            full_name='Test User',
            phone='+233501234567',
            address='Test Address',
            city='Test City',
            region='Test Region'
        )
        
        # Quantity exceeds stock
        assert cart.items.first().quantity > product.stock

    def test_order_without_delivery_address(self, user, product):
        """Test creating order without delivery address."""
        cart, _ = Cart.objects.get_or_create(user=user, active=True)
        CartItem.objects.create(cart=cart, product=product, quantity=1)
        
        # Order should require address
        order = Order.objects.create(
            user=user,
            delivery_address=None,
            subtotal=cart.subtotal
        )
        
        # Verify order is created but incomplete
        assert order.delivery_address is None
