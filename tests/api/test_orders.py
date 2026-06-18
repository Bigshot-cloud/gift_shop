import pytest
from rest_framework import status

pytestmark = pytest.mark.django_db


class TestOrdersAPI:
    def test_list_orders_authenticated(self, authenticated_client, sample_order):
        client, user = authenticated_client
        sample_order.user = user
        sample_order.save()

        response = client.get('/api/orders/')
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1

    def test_list_orders_anonymous(self, api_client):
        response = api_client.get('/api/orders/')
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_retrieve_own_order(self, authenticated_client, sample_order):
        client, user = authenticated_client
        sample_order.user = user
        sample_order.save()

        response = client.get(f'/api/orders/{sample_order.id}/')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['id'] == sample_order.id

    def test_cannot_retrieve_others_order(self, authenticated_client, sample_order):
        client, user = authenticated_client
        # sample_order has a different user

        response = client.get(f'/api/orders/{sample_order.id}/')
        assert response.status_code == status.HTTP_404_NOT_FOUND
