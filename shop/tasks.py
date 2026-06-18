import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Product
from core.models import SiteSetting

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def send_low_stock_alerts_task(self):
    """Send alerts for products with low stock"""
    try:
        site_setting = SiteSetting.objects.order_by('-updated_at').first()
        threshold = site_setting.low_stock_threshold if site_setting else 5
    except:
        threshold = 5

    low_stock_products = Product.objects.filter(
        stock__lte=threshold,
        is_active=True
    )

    if not low_stock_products.exists():
        return {'alert_count': 0}

    alert_message = 'Low Stock Alert:\n\n'
    for product in low_stock_products:
        alert_message += f'- {product.name}: {product.stock} units\n'

    try:
        send_mail(
            'Low Stock Alert',
            alert_message,
            settings.DEFAULT_FROM_EMAIL,
            [settings.EMAIL_HOST_USER or 'admin@velvetandvines.com'],
            fail_silently=True,
        )
        logger.info(f'Sent low stock alert for {len(low_stock_products)} products')
    except Exception as e:
        logger.error(f'Failed to send low stock alert: {str(e)}')

    return {'alert_count': len(low_stock_products)}
