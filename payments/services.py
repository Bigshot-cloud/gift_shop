import hashlib
import hmac
import uuid
import requests
import logging
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Payment, PaymentCallback, WebhookEvent, PaymentLog, PaymentReconciliationLog

logger = logging.getLogger(__name__)


def verify_paystack_signature(headers, raw_body):
    signature = headers.get('X-Paystack-Signature')
    if not signature or not settings.PAYSTACK_SECRET_KEY:
        return False
    expected = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode('utf-8'),
        raw_body,
        hashlib.sha512
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_flutterwave_signature(headers, raw_body):
    signature = headers.get('verif-hash') or headers.get('Verif-Hash')
    if not signature or not settings.FLUTTERWAVE_SECRET_KEY:
        return False
    expected = hmac.new(
        settings.FLUTTERWAVE_SECRET_KEY.encode('utf-8'),
        raw_body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_mobile_money_signature(headers, raw_body):
    signature = headers.get('X-MobileMoney-Signature')
    if not signature or not settings.MOBILE_MONEY_API_KEY:
        return False
    expected = hmac.new(
        settings.MOBILE_MONEY_API_KEY.encode('utf-8'),
        raw_body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def extract_webhook_metadata(provider, payload):
    if provider == 'paystack':
        data = payload.get('data', {})
        return (
            str(data.get('id') or payload.get('id') or uuid.uuid4()),
            payload.get('event'),
            data.get('reference')
        )

    if provider == 'flutterwave':
        data = payload.get('data', {})
        return (
            str(data.get('id') or payload.get('id') or uuid.uuid4()),
            payload.get('event') or payload.get('status'),
            data.get('tx_ref') or payload.get('txRef')
        )

    if provider == 'mobile_money':
        return (
            payload.get('transaction_id') or str(uuid.uuid4()),
            payload.get('status'),
            payload.get('reference')
        )

    return (str(uuid.uuid4()), None, None)


def record_webhook_event(provider, event_id, event_type, reference, payment, payload, headers, duplicate=False, processed=False):
    return WebhookEvent.objects.create(
        provider=provider,
        event_id=event_id,
        event_type=event_type,
        reference=reference,
        payment=payment,
        payload=payload,
        headers=headers,
        duplicate=duplicate,
        processed=processed,
        processed_at=timezone.now() if processed else None,
    )


def process_provider_webhook(provider, callback_data, headers, raw_body=b''):
    verification = {
        'paystack': verify_paystack_signature,
        'flutterwave': verify_flutterwave_signature,
        'mobile_money': verify_mobile_money_signature,
    }

    verifier = verification.get(provider)
    if not verifier or not verifier(headers, raw_body):
        raise ValidationError('Invalid webhook signature')

    event_id, event_type, reference = extract_webhook_metadata(provider, callback_data)
    if not reference:
        raise ValidationError('Webhook callback missing payment reference')

    payment = Payment.objects.filter(reference=reference).first()
    duplicate = WebhookEvent.objects.filter(provider=provider, event_id=event_id).exists()
    record_webhook_event(
        provider=provider,
        event_id=event_id,
        event_type=event_type,
        reference=reference,
        payment=payment,
        payload=callback_data,
        headers=headers,
        duplicate=duplicate,
        processed=not duplicate,
    )

    if duplicate:
        logger.info(f"Duplicate webhook received for {provider} {event_id}")
        return payment

    if not payment:
        raise ValidationError('Payment not found for webhook reference')

    PaymentCallback.objects.create(
        payment=payment,
        provider=provider,
        event_id=event_id,
        event_type=event_type,
        callback_data=callback_data,
        headers=headers,
        processed=True,
    )

    status_value = None
    if provider == 'paystack':
        if event_type == 'charge.success':
            status_value = 'completed'
            payment.transaction_id = callback_data.get('data', {}).get('id')
        elif event_type in ['charge.failed', 'charge.dispute.create']:
            status_value = 'failed'

    elif provider == 'flutterwave':
        if callback_data.get('status') == 'successful':
            status_value = 'completed'
            payment.transaction_id = callback_data.get('transaction_id') or callback_data.get('data', {}).get('id')
        elif callback_data.get('status') in ['failed', 'cancelled']:
            status_value = 'failed'

    elif provider == 'mobile_money':
        if callback_data.get('status') == 'success':
            status_value = 'completed'
            payment.transaction_id = callback_data.get('transaction_id')
        elif callback_data.get('status') in ['failed', 'cancelled']:
            status_value = 'failed'

    if status_value:
        previous_status = payment.status
        payment.status = status_value
        payment.payment_data = callback_data
        payment.updated_at = timezone.now()
        payment.last_verified_at = timezone.now()
        payment.save()

        PaymentLog.objects.create(
            payment=payment,
            event=f'webhook.{provider}.{event_type}',
            message=f'Webhook updated payment status from {previous_status} to {payment.status}',
            details={'provider': provider, 'event_type': event_type, 'reference': reference, 'duplicate': duplicate},
        )

    return payment


class PaymentService:
    """Base payment service class"""

    def __init__(self, payment_method):
        self.payment_method = payment_method

    def generate_reference(self):
        """Generate unique payment reference"""
        return f"{self.payment_method}_{uuid.uuid4().hex[:16].upper()}"

    def initiate_payment(self, order, user, amount, currency='GBP'):
        """Initiate payment process"""
        raise NotImplementedError

    def verify_payment(self, reference):
        """Verify payment status"""
        raise NotImplementedError

    def process_callback(self, callback_data, headers=None, raw_body=b''):
        """Process payment provider callback"""
        return process_provider_webhook(self.payment_method, callback_data, headers, raw_body)


class PaystackService(PaymentService):
    """Paystack payment service"""

    def __init__(self):
        super().__init__('paystack')
        self.secret_key = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
        self.public_key = getattr(settings, 'PAYSTACK_PUBLIC_KEY', '')
        self.base_url = 'https://api.paystack.co'

    def initiate_payment(self, order, user, amount, currency='GBP'):
        """Initialize Paystack payment"""
        if not self.secret_key:
            raise ValidationError("Paystack secret key not configured")

        headers = {
            'Authorization': f'Bearer {self.secret_key}',
            'Content-Type': 'application/json'
        }

        data = {
            'email': user.email,
            'amount': int(amount * 100),  # Paystack expects kobo
            'currency': currency,
            'reference': self.generate_reference(),
            'callback_url': f"{settings.SITE_URL}/payments/callback/paystack/",
            'metadata': {
                'order_id': order.id,
                'user_id': user.id,
            }
        }

        response = requests.post(
            f"{self.base_url}/transaction/initialize",
            json=data,
            headers=headers
        )

        if response.status_code == 200:
            result = response.json()
            if result['status']:
                payment = Payment.objects.create(
                    order=order,
                    user=user,
                    payment_method=self.payment_method,
                    amount=amount,
                    currency=currency,
                    reference=data['reference'],
                    status='pending',
                    payment_data=result
                )
                logger.info(f"Paystack payment initiated: {data['reference']} for order {order.order_number}")
                return {
                    'payment': payment,
                    'authorization_url': result['data']['authorization_url'],
                    'reference': data['reference']
                }

        logger.error(f"Failed to initialize Paystack payment for order {order.order_number}")
        raise ValidationError("Failed to initialize Paystack payment")

    def verify_payment(self, reference):
        """Verify Paystack payment"""
        headers = {
            'Authorization': f'Bearer {self.secret_key}',
        }

        response = requests.get(
            f"{self.base_url}/transaction/verify/{reference}",
            headers=headers
        )

        if response.status_code == 200:
            result = response.json()
            if result['status']:
                data = result['data']
                payment = Payment.objects.get(reference=reference)
                payment.status = 'completed' if data['status'] == 'success' else 'failed'
                payment.transaction_id = data['id']
                payment.payment_data = result
                payment.last_verified_at = timezone.now()
                payment.save()
                return payment

        return None


class FlutterwaveService(PaymentService):
    """Flutterwave payment service"""

    def __init__(self):
        super().__init__('flutterwave')
        self.secret_key = getattr(settings, 'FLUTTERWAVE_SECRET_KEY', '')
        self.public_key = getattr(settings, 'FLUTTERWAVE_PUBLIC_KEY', '')
        self.base_url = 'https://api.flutterwave.com/v3'

    def initiate_payment(self, order, user, amount, currency='GBP'):
        """Initialize Flutterwave payment"""
        if not self.secret_key:
            raise ValidationError("Flutterwave secret key not configured")

        headers = {
            'Authorization': f'Bearer {self.secret_key}',
            'Content-Type': 'application/json'
        }

        data = {
            'tx_ref': self.generate_reference(),
            'amount': str(amount),
            'currency': currency,
            'redirect_url': f"{settings.SITE_URL}/payments/callback/flutterwave/",
            'customer': {
                'email': user.email,
                'name': f"{user.first_name} {user.last_name}".strip() or user.username,
            },
            'customizations': {
                'title': 'Velvet & Vines Order',
                'description': f'Payment for Order #{order.order_number}',
            },
            'meta': {
                'order_id': order.id,
                'user_id': user.id,
            }
        }

        response = requests.post(
            f"{self.base_url}/payments",
            json=data,
            headers=headers
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('status') == 'success':
                payment = Payment.objects.create(
                    order=order,
                    user=user,
                    payment_method=self.payment_method,
                    amount=amount,
                    currency=currency,
                    reference=data['tx_ref'],
                    status='pending',
                    payment_data=result
                )
                return {
                    'payment': payment,
                    'authorization_url': result['data']['link'],
                    'reference': data['tx_ref']
                }

        raise ValidationError("Failed to initialize Flutterwave payment")

    def verify_payment(self, reference):
        """Verify Flutterwave payment"""
        headers = {
            'Authorization': f'Bearer {self.secret_key}',
        }

        response = requests.get(
            f"{self.base_url}/transactions/{reference}/verify",
            headers=headers
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('status') == 'success':
                data = result['data']
                payment = Payment.objects.get(reference=reference)
                payment.status = 'completed' if data['status'] == 'successful' else 'failed'
                payment.transaction_id = str(data['id'])
                payment.payment_data = result
                payment.last_verified_at = timezone.now()
                payment.save()
                return payment

        return None


class MobileMoneyService(PaymentService):
    """Mobile Money payment service"""

    def __init__(self):
        super().__init__('mobile_money')
        self.api_key = getattr(settings, 'MOBILE_MONEY_API_KEY', '')
        self.base_url = getattr(settings, 'MOBILE_MONEY_BASE_URL', '')

    def initiate_payment(self, order, user, amount, currency='GBP'):
        """Initialize Mobile Money payment"""
        if not self.api_key:
            raise ValidationError("Mobile Money API key not configured")

        reference = self.generate_reference()

        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method=self.payment_method,
            amount=amount,
            currency=currency,
            reference=reference,
            status='pending',
        )

        return {
            'payment': payment,
            'reference': reference,
            'message': 'Mobile Money payment initiated. Please complete payment on your device.'
        }

    def verify_payment(self, reference):
        """Verify Mobile Money payment"""
        return None

    def process_callback(self, callback_data, headers=None, raw_body=b''):
        """Process Mobile Money callback"""
        return process_provider_webhook(self.payment_method, callback_data, headers, raw_body)


def reconcile_payment(payment):
    previous_status = payment.status
    service = get_payment_service(payment.payment_method)
    verified_payment = service.verify_payment(payment.reference)

    if not verified_payment:
        PaymentReconciliationLog.objects.create(
            payment=payment,
            provider=payment.payment_method,
            reference=payment.reference,
            previous_status=previous_status,
            reconciled_status=payment.status,
            result='unverified',
            details={'message': 'Unable to verify payment status from provider'},
        )
        return payment

    reconciled_status = verified_payment.status
    PaymentReconciliationLog.objects.create(
        payment=payment,
        provider=payment.payment_method,
        reference=payment.reference,
        previous_status=previous_status,
        reconciled_status=reconciled_status,
        result='matched' if reconciled_status == previous_status else 'corrected',
        details={'provider_response': verified_payment.payment_data},
    )

    if reconciled_status != previous_status:
        logger.info(f"Reconciled {payment.reference}: {previous_status} -> {reconciled_status}")

    return verified_payment


def reconcile_all_payments():
    payments = Payment.objects.filter(status__in=['pending', 'processing', 'completed'])
    return [reconcile_payment(payment) for payment in payments]


def get_payment_service(payment_method):
    """Factory function to get payment service"""
    services = {
        'paystack': PaystackService,
        'flutterwave': FlutterwaveService,
        'mobile_money': MobileMoneyService,
    }

    service_class = services.get(payment_method)
    if service_class:
        return service_class()
    raise ValueError(f"Unsupported payment method: {payment_method}")