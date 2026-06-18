import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Payment, PaymentLog

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Payment)
def create_payment_log(sender, instance, created, **kwargs):
    event = 'payment.created' if created else 'payment.updated'
    details = {
        'status': instance.status,
        'reference': instance.reference,
        'transaction_id': instance.transaction_id,
        'amount': str(instance.amount),
        'currency': instance.currency,
    }
    PaymentLog.objects.create(
        payment=instance,
        event=event,
        message=f'Payment {instance.reference} saved with status {instance.status}',
        details=details,
    )
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Payment, PaymentLog

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Payment)
def create_payment_log(sender, instance, created, **kwargs):
    event = 'payment.created' if created else 'payment.updated'
    details = {
        'status': instance.status,
        'reference': instance.reference,
        'transaction_id': instance.transaction_id,
        'amount': str(instance.amount),
        'currency': instance.currency,
    }
    PaymentLog.objects.create(
        payment=instance,
        event=event,
        message=f'Payment {instance.reference} saved with status {instance.status}',
        details=details,
    )
    logger.info('payment.log.created', extra={'payment_reference': instance.reference, 'event': event, 'status': instance.status})


@receiver(post_save, sender=Payment)
def update_order_status_on_payment(sender, instance, created, **kwargs):
    """Update order status when payment is completed and track coupon usage"""
    if instance.status == 'completed' and instance.order.status == 'pending':
        # Update order status
        instance.order.status = 'processing'
        instance.order.payment_status = 'paid'
        instance.order.save()

        # Track coupon usage if coupon was applied
        if instance.order.coupon:
            from core.models import CouponUsage
            CouponUsage.objects.create(
                coupon=instance.order.coupon,
                user=instance.order.user,
                session_key=None,  # We don't have session key here
                order=instance.order,
                discount_amount=instance.order.discount_amount
            )

            # Update coupon usage count
            instance.order.coupon.apply_coupon(instance.order.user)
