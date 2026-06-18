import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('MrsPriddy')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Celery Beat Schedule for periodic tasks
app.conf.beat_schedule = {
    # Payment reconciliation every 15 minutes
    'reconcile-payments': {
        'task': 'payments.tasks.reconcile_payments_task',
        'schedule': 15 * 60,  # 15 minutes
    },
    # Retry failed payment verification every hour
    'retry-failed-payments': {
        'task': 'payments.tasks.retry_failed_payments_task',
        'schedule': 60 * 60,  # 1 hour
    },
    # Clean up abandoned carts daily at 3 AM
    'cleanup-abandoned-carts': {
        'task': 'cart.tasks.cleanup_abandoned_carts_task',
        'schedule': crontab(hour=3, minute=0),
    },
    # Send low stock alerts daily at 9 AM
    'send-low-stock-alerts': {
        'task': 'shop.tasks.send_low_stock_alerts_task',
        'schedule': crontab(hour=9, minute=0),
    },
    # Generate daily sales summary at 10 PM
    'generate-sales-summary': {
        'task': 'orders.tasks.generate_daily_sales_summary_task',
        'schedule': crontab(hour=22, minute=0),
    },
    # Retry failed emails every 30 minutes
    'retry-failed-emails': {
        'task': 'core.tasks.retry_failed_emails_task',
        'schedule': 30 * 60,  # 30 minutes
    },
    # Monitor webhook failures every 5 minutes
    'check-webhook-failures': {
        'task': 'payments.tasks.check_webhook_failures_task',
        'schedule': 5 * 60,  # 5 minutes
    },
    # Cleanup stale webhook events weekly on Sunday at 4 AM
    'cleanup-stale-webhooks': {
        'task': 'payments.tasks.cleanup_stale_webhooks_task',
        'schedule': crontab(day_of_week=6, hour=4, minute=0),
    },
}

# Celery configuration
app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)


@app.task(bind=True)
def debug_task(self):
    return f'Request: {self.request!r}'
