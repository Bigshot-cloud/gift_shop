import logging
from celery import shared_task
from django.utils import timezone
from django.db.models import Sum
from .models import Order

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def generate_daily_sales_summary_task(self):
    """Generate daily sales summary"""
    today = timezone.now().date()
    orders_today = Order.objects.filter(
        created_at__date=today,
        status__in=['completed', 'processing'],
        payment_status='paid'
    )

    total_revenue = orders_today.aggregate(
        total=Sum('total')
    )['total'] or 0

    summary = {
        'date': str(today),
        'order_count': orders_today.count(),
        'total_revenue': float(total_revenue),
        'average_order_value': float(total_revenue / orders_today.count()) if orders_today.exists() else 0,
    }

    logger.info(f'Daily sales summary: {summary}')
    return summary
