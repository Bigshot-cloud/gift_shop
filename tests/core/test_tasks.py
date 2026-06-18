import pytest
from unittest.mock import patch

from core.tasks import send_welcome_email_task, send_order_confirmation_email_task


def test_send_welcome_email_task_calls_email_service(user):
    with patch('core.tasks.send_welcome_email') as mocked_send:
        result = send_welcome_email_task(user.id)

    mocked_send.assert_called_once_with(user)
    assert result['status'] == 'sent'
    assert result['user_id'] == user.id


@pytest.mark.django_db
def test_send_order_confirmation_email_task_calls_email_service(order):
    from core.tasks import send_order_confirmation_email

    with patch('core.tasks.send_order_confirmation_email') as mocked_send:
        result = send_order_confirmation_email_task(order.id)

    mocked_send.assert_called_once_with(order)
    assert result['status'] == 'sent'
    assert result['order_id'] == order.id
