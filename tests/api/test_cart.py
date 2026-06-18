import pytest
from rest_framework import status
import factory


pytestmark = pytest.mark.django_db


class TestCartAPI:
    def test_list_empty_cart(self, api_client):
        response = api_client.get('/api/cart/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items'] == []

    def test_add_product_to_cart(self, api_client, sample_product):
        response = api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 2,
        })
        assert response.status_code == status.HTTP_201_CREATED
        assert len(response.data['items']) == 1
        assert response.data['items'][0]['quantity'] == 2

    def test_add_invalid_product(self, api_client):
        response = api_client.post('/api/cart/', {
            'product_id': 999999,
            'quantity': 1,
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_exceeds_stock(self, api_client, sample_product):
        response = api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 100,
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_cart_item(self, api_client, sample_product):
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 1,
        })
        response = api_client.post('/api/cart/update/', {
            'product_id': sample_product.id,
            'quantity': 3,
        })
        assert response.status_code == status.HTTP_200_OK
        assert response.data['items'][0]['quantity'] == 3

    def test_remove_from_cart(self, api_client, sample_product):
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 1,
        })
        response = api_client.post('/api/cart/remove/', {
            'product_id': sample_product.id,
        })
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['items']) == 0

    def test_update_with_invalid_quantity(self, api_client, sample_product):
        api_client.post('/api/cart/', {
            'product_id': sample_product.id,
            'quantity': 1,
        })
        response = api_client.post('/api/cart/update/', {
            'product_id': sample_product.id,
            'quantity': 'invalid',
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST
