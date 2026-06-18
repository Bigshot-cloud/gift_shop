import pytest
from django.core.management import call_command
from io import StringIO

from orders.models import Order
from shop.models import Product


@pytest.mark.django_db
def test_sales_report_command_outputs_summary(order, product):
    order.status = 'completed'
    order.payment_status = 'paid'
    order.save()

    output = StringIO()
    call_command('sales_report', '--days', '30', stdout=output)

    content = output.getvalue()
    assert 'Sales Report - Last 30 Days' in content
    assert 'Orders:' in content
    assert 'Total Revenue:' in content
    assert 'Average Order Value:' in content
    assert 'Low Stock Products:' in content
