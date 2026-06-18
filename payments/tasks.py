import logging
from celery import shared_task
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from .models import Payment, WebhookEvent
from .services import get_payment_service, reconcile_payment

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def verify_payment_status_task(self, reference):
    try:
        payment = Payment.objects.get(reference=reference)
    except ObjectDoesNotExist:
        return {'reference': reference, 'status': 'missing'}

    service = get_payment_service(payment.payment_method)
    verified_payment = service.verify_payment(reference)
    if verified_payment:
        if verified_payment.status == 'completed':
            order = verified_payment.order
            order.payment_status = 'paid'
            if order.status != 'completed':
                order.status = 'completed'
            order.save()
        return {
            'reference': reference,
            'status': verified_payment.status,
        }

    return {'reference': reference, 'status': 'unverified'}


@shared_task(bind=True)
def reconcile_payments_task(self):
    """Reconcile all pending/processing/completed payments"""
    payments = Payment.objects.filter(status__in=['pending', 'processing', 'completed'])
    results = []

    for payment in payments:
        reconciled_payment = reconcile_payment(payment)
        results.append({
            'reference': payment.reference,
            'previous_status': payment.status,
            'reconciled_status': reconciled_payment.status if reconciled_payment else payment.status,
        })

    logger.info(f'Reconciliation complete: {len(results)} payments processed')
    return results


@shared_task(bind=True)
def retry_failed_payments_task(self):
    """Retry verification of failed and pending payments"""
    failed_payments = Payment.objects.filter(status__in=['failed', 'pending']).filter(
        last_verified_at__isnull=True
    ) | Payment.objects.filter(
        status__in=['failed', 'pending'],
        last_verified_at__lt=timezone.now() - timezone.timedelta(hours=1)
    )

    retried = 0
    for payment in failed_payments[:100]:  # Limit to 100 per run
        try:
            verify_payment_status_task.delay(payment.reference)
            retried += 1
        except Exception as e:
            logger.error(f'Failed to retry payment {payment.reference}: {str(e)}')

    logger.info(f'Queued {retried} failed payments for retry verification')
    return {'retried': retried}


@shared_task(bind=True)
def check_webhook_failures_task(self):
    """Monitor and alert on webhook failures"""
    failed_events = WebhookEvent.objects.filter(processed=False).filter(
        created_at__lt=timezone.now() - timezone.timedelta(hours=1)
    )

    failure_count = failed_events.count()
    if failure_count > 0:
        logger.warning(f'Found {failure_count} unprocessed webhook events older than 1 hour')

    return {'unprocessed_webhooks': failure_count}


@shared_task(bind=True)
def cleanup_stale_webhooks_task(self):
    """Clean up processed webhook events older than 30 days"""
    cutoff = timezone.now() - timezone.timedelta(days=30)
    deleted_count, _ = WebhookEvent.objects.filter(
        processed=True,
        created_at__lt=cutoff
    ).delete()

    logger.info(f'Cleaned up {deleted_count} stale webhook events')
    return {'deleted_webhooks': deleted_count}
