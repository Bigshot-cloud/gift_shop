import pytest
from rest_framework import status
from unittest.mock import patch, MagicMock

pytestmark = pytest.mark.django_db


class TestPaymentInitiationAPI:
    @patch('api.views.get_payment_service')
    def test_initiate_payment_authenticated(self, mock_service, authenticated_client, sample_order):
        client, user = authenticated_client
        sample_order.user = user
        sample_order.save()

        mock_payment_service = MagicMock()
        mock_service.return_value = mock_payment_service
        mock_payment_service.initiate_payment.return_value = {
            'reference': 'PAYSTACK_TEST_REF',
            'authorization_url': 'https://checkout.paystack.com/test',
            'message': 'Payment initiated',
        }

        response = client.post('/api/payments/initiate/', {
            'order_id': sample_order.id,
            'payment_method': 'paystack',
        }, format='json')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['reference'] == 'PAYSTACK_TEST_REF'

    def test_initiate_payment_order_not_found(self, api_client):
        response = api_client.post('/api/payments/initiate/', {
            'order_id': 999999,
            'payment_method': 'paystack',
        }, format='json')
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_initiate_payment_not_pending(self, authenticated_client, sample_order):
        client, user = authenticated_client
        sample_order.user = user
        sample_order.payment_status = 'paid'
        sample_order.save()

        response = client.post('/api/payments/initiate/', {
            'order_id': sample_order.id,
            'payment_method': 'paystack',
        }, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_initiate_payment_ownership_mismatch(self, authenticated_client, sample_order):
        client, user = authenticated_client
        # sample_order has a different user
        response = client.post('/api/payments/initiate/', {
            'order_id': sample_order.id,
            'payment_method': 'paystack',
        }, format='json')
        assert response.status_code == status.HTTP_403_FORBIDDEN


class TestPaymentVerificationAPI:
    @patch('api.views.get_payment_service')
    def test_verify_payment(self, mock_service, api_client, sample_payment):
        mock_payment_service = MagicMock()
        mock_service.return_value = mock_payment_service
        mock_payment_service.verify_payment.return_value = sample_payment

        response = api_client.post('/api/payments/verify/', {
            'reference': sample_payment.reference,
        }, format='json')

        assert response.status_code == status.HTTP_200_OK

    def test_verify_payment_not_found(self, api_client):
        response = api_client.post('/api/payments/verify/', {
            'reference': 'NONEXISTENT_REF',
        }, format='json')
        assert response.status_code == status.HTTP_404_NOT_FOUND
