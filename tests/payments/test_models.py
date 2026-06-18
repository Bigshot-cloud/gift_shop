import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock
from payments.models import Payment, PaymentCallback
from payments.services import PaymentService, PaystackService
from conftest import UserFactory, OrderFactory


@pytest.mark.django_db
class TestPayment:
    """Test Payment model."""

    def test_payment_creation(self, order, user):
        """Test creating a payment."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001'
        )
        assert payment.user == user
        assert payment.order == order

    def test_payment_str(self, order, user):
        """Test payment string representation."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001'
        )
        assert 'TEST-001' in str(payment)

    def test_payment_status_choices(self, order, user):
        """Test payment status choices."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001',
            status='pending'
        )
        assert payment.status == 'pending'

    def test_payment_is_successful(self, order, user):
        """Test is_successful property."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001',
            status='completed'
        )
        assert payment.is_successful is True

    def test_payment_is_not_successful(self, order, user):
        """Test is_successful property when not completed."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001',
            status='pending'
        )
        assert payment.is_successful is False

    def test_payment_default_currency(self, order, user):
        """Test default currency."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001'
        )
        assert payment.currency == 'GBP'


@pytest.mark.django_db
class TestPaymentCallback:
    """Test PaymentCallback model."""

    def test_payment_callback_creation(self, order, user):
        """Test creating a payment callback."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001'
        )
        
        callback = PaymentCallback.objects.create(
            payment=payment,
            callback_data={'status': 'success'},
            processed=False
        )
        
        assert callback.payment == payment
        assert callback.processed is False

    def test_payment_callback_str(self, order, user):
        """Test callback string representation."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001'
        )
        
        callback = PaymentCallback.objects.create(
            payment=payment,
            callback_data={'status': 'success'}
        )
        
        assert 'Callback' in str(callback)


@pytest.mark.django_db
class TestPaymentService:
    """Test Payment service classes."""

    def test_payment_service_generate_reference(self):
        """Test reference generation."""
        service = PaymentService('test_method')
        ref1 = service.generate_reference()
        ref2 = service.generate_reference()
        
        assert ref1.startswith('test_method_')
        assert ref1 != ref2

    def test_payment_service_not_implemented(self):
        """Test that base service raises NotImplementedError."""
        service = PaymentService('test')
        
        with pytest.raises(NotImplementedError):
            service.initiate_payment(None, None, 0)

    @patch('payments.services.requests.post')
    def test_paystack_service_initialization(self, mock_post):
        """Test PaystackService initialization."""
        service = PaystackService()
        assert service.payment_method == 'paystack'
        assert service.base_url == 'https://api.paystack.co'

    def test_paystack_service_missing_secret_key(self, order, user):
        """Test PaystackService with missing secret key."""
        service = PaystackService()
        service.secret_key = ''
        
        with pytest.raises(Exception):
            service.initiate_payment(order, user, Decimal('100.00'))


@pytest.mark.django_db
class TestPaymentWorkflow:
    """Test payment workflow scenarios."""

    def test_complete_payment_flow(self, order, user):
        """Test complete payment lifecycle."""
        # Create payment
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-001',
            status='pending'
        )
        
        assert payment.status == 'pending'
        assert payment.is_successful is False
        
        # Update to processing
        payment.status = 'processing'
        payment.save()
        assert payment.status == 'processing'
        
        # Mark as completed
        payment.status = 'completed'
        payment.save()
        assert payment.is_successful is True

    def test_payment_failure_workflow(self, order, user):
        """Test payment failure workflow."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-FAIL'
        )
        
        payment.status = 'failed'
        payment.save()
        
        assert payment.is_successful is False

    def test_payment_with_callback(self, order, user):
        """Test payment with callback."""
        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method='paystack',
            amount=Decimal('100.00'),
            reference='TEST-CALLBACK'
        )
        
        callback = PaymentCallback.objects.create(
            payment=payment,
            callback_data={'event': 'charge.success', 'data': {'status': 'success'}}
        )
        
        assert payment.callbacks.count() == 1
        assert callback.callback_data['event'] == 'charge.success'

    def test_multiple_payment_methods(self, user):
        """Test payments with different methods."""
        from orders.models import Order, DeliveryAddress
        payment_methods = ['paystack', 'flutterwave', 'mobile_money']

        for method in payment_methods:
            # Create a separate order for each payment method
            address = DeliveryAddress.objects.create(
                user=user,
                full_name='Test User',
                phone='1234567890',
                address='Test Address',
                city='Test City',
                region='Test Region'
            )
            order = Order.objects.create(
                user=user,
                delivery_address=address,
                subtotal=Decimal('100.00'),
                delivery_fee=Decimal('10.00')
            )
            payment = Payment.objects.create(
                order=order,
                user=user,
                payment_method=method,
                amount=Decimal('100.00'),
                reference=f'TEST-{method.upper()}'
            )
            assert payment.payment_method == method
