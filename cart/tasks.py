import logging
from celery import shared_task
from django.utils import timezone
from .models import Cart

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def cleanup_abandoned_carts_task(self):
    """Clean up inactive carts older than 30 days"""
    cutoff = timezone.now() - timezone.timedelta(days=30)
    deleted_count, _ = Cart.objects.filter(
        active=False,
        updated_at__lt=cutoff
    ).delete()

    logger.info(f'Cleaned up {deleted_count} abandoned carts')
    return {'deleted_carts': deleted_count}
