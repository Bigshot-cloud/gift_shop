import pytest

from shop.models import InventoryLog


def test_product_low_stock_threshold(product):
    product.stock = 2
    product.save()

    assert product.low_stock is True


def test_inventory_log_string_representation(product, order):
    entry = InventoryLog.objects.create(
        product=product,
        order=order,
        action='sale',
        quantity=1,
        remaining_stock=product.stock - 1,
        note='Stock deducted for test order'
    )

    assert 'Sale 1 for' in str(entry)
    assert entry.remaining_stock == product.stock - 1
