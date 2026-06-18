try:
    from celery import shared_task
except ImportError:
    class _DummyTask:
        request = None

    def shared_task(*decorator_args, **decorator_kwargs):
        bind = decorator_kwargs.get('bind', False)

        def decorator(func):
            def wrapper(*f_args, **f_kwargs):
                if bind:
                    return func(_DummyTask(), *f_args, **f_kwargs)
                return func(*f_args, **f_kwargs)

            def delay(*args, **kwargs):
                if bind:
                    return func(_DummyTask(), *args, **kwargs)
                return func(*args, **kwargs)

            wrapper.delay = delay
            return wrapper

        return decorator

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
import logging

from .email_services import send_welcome_email, send_order_confirmation_email
from payments.tasks import verify_payment_status_task

User = get_user_model()
logger = logging.getLogger(__name__)


@shared_task(bind=True)
def send_welcome_email_task(self, user_id):
    try:
        user = User.objects.get(pk=user_id)
        send_welcome_email(user)
        return {'user_id': user_id, 'status': 'sent'}
    except ObjectDoesNotExist:
        return {'user_id': user_id, 'status': 'missing'}


@shared_task(bind=True)
def send_order_confirmation_email_task(self, order_id):
    from orders.models import Order

    try:
        order = Order.objects.get(pk=order_id)
        if order.user and order.user.email:
            send_order_confirmation_email(order)
            return {'order_id': order_id, 'status': 'sent'}
    except ObjectDoesNotExist:
        return {'order_id': order_id, 'status': 'missing'}

    return {'order_id': order_id, 'status': 'skipped'}


@shared_task(bind=True)
def retry_failed_emails_task(self):
    """Retry sending failed emails (placeholder for email queue integration)"""
    logger.info('Email retry task executed')
    return {'status': 'completed'}
