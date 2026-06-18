import pytest
from rest_framework import status
import json

pytestmark = pytest.mark.django_db


class TestCheckoutAPI:
    def test_checkout_empty_cart_fails(self, api_client):
        response = api_client.post('/api/checkout/', {
            'payment_method': 'paystack',
            'delivery_address': {
                'full_name': 'John Doe',
                'phone': '+1234567890',
                'address': '123 Main St',
                'city': 'New York',
                'region': 'NY',
            }
        }, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_checkout_valid_cart(self, api_client, sample_product):
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 2,
        })
        response = api_client.post('/api/checkout/', {
            'payment_method': 'paystack',
            'delivery_address': {
                'full_name': 'Jane Smith',
                'phone': '+1234567890',
                'address': '456 Main St',
                'city': 'Boston',
                'region': 'MA',
            }
        }, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'pending'
        assert response.data['payment_status'] == 'pending'

    def test_checkout_reduces_stock(self, api_client, sample_product):
        initial_stock = sample_product.stock
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 5,
        })
        api_client.post('/api/checkout/', {
            'payment_method': 'paystack',
            'delivery_address': {
                'full_name': 'John Doe',
                'phone': '+1234567890',
                'address': '123 Main St',
                'city': 'New York',
                'region': 'NY',
            }
        }, format='json')
        sample_product.refresh_from_db()
        assert sample_product.stock == initial_stock - 5

    def test_checkout_missing_delivery_address(self, api_client, sample_product):
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 1,
        })
        response = api_client.post('/api/checkout/', {
            'payment_method': 'paystack',
        }, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_checkout_invalid_payment_method(self, api_client, sample_product):
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 1,
        })
        response = api_client.post('/api/checkout/', {
            'payment_method': 'invalid_method',
            'delivery_address': {
                'full_name': 'John Doe',
                'phone': '+1234567890',
                'address': '123 Main St',
                'city': 'New York',
                'region': 'NY',
            }
        }, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
