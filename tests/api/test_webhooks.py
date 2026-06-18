import pytest
from rest_framework import status
from unittest.mock import patch, MagicMock
import json
import hmac
import hashlib
from django.test import Client
from django.conf import settings
from payments.models import Payment, WebhookEvent
import factory

pytestmark = pytest.mark.django_db


class TestPaystackWebhook:
    def _create_paystack_signature(self, raw_body):
        """Create a valid Paystack webhook signature"""
        return hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode('utf-8'),
            raw_body,
            hashlib.sha512
        ).hexdigest()

    def test_valid_webhook_signature(self, sample_payment):
        client = Client()
        payload = {
            'event': 'charge.success',
            'data': {
                'reference': sample_payment.reference,
                'id': '123456',
                'status': 'success',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')
        signature = self._create_paystack_signature(raw_body)

        response = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )
        assert response.status_code == status.HTTP_200_OK

    def test_invalid_webhook_signature(self, sample_payment):
        client = Client()
        payload = {
            'event': 'charge.success',
            'data': {
                'reference': sample_payment.reference,
                'id': '123456',
                'status': 'success',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')

        response = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE='invalid_signature',
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_duplicate_webhook_event(self, sample_payment):
        """Test that duplicate webhook events are handled correctly"""
        client = Client()
        payload = {
            'event': 'charge.success',
            'data': {
                'reference': sample_payment.reference,
                'id': '123456',
                'status': 'success',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')
        signature = self._create_paystack_signature(raw_body)

        response1 = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )
        assert response1.status_code == status.HTTP_200_OK

        response2 = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )
        assert response2.status_code == status.HTTP_200_OK

        webhook_events = WebhookEvent.objects.filter(provider='paystack')
        assert webhook_events.count() == 2
        duplicates = webhook_events.filter(duplicate=True)
        assert duplicates.exists()

    def test_webhook_missing_reference(self):
        """Test that webhook without reference fails"""
        client = Client()
        payload = {
            'event': 'charge.success',
            'data': {
                'id': '123456',
                'status': 'success',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')
        signature = self._create_paystack_signature(raw_body)

        response = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestFlutterwaveWebhook:
    def _create_flutterwave_signature(self, raw_body):
        """Create a valid Flutterwave webhook signature"""
        return hmac.new(
            settings.FLUTTERWAVE_SECRET_KEY.encode('utf-8'),
            raw_body,
            hashlib.sha256
        ).hexdigest()

    def test_valid_flutterwave_webhook(self, sample_payment):
        client = Client()
        payload = {
            'status': 'successful',
            'data': {
                'tx_ref': sample_payment.reference,
                'id': '987654',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')
        signature = self._create_flutterwave_signature(raw_body)

        response = client.post(
            '/payments/callback/flutterwave/',
            data=raw_body,
            content_type='application/json',
            HTTP_VERIF_HASH=signature,
        )
        assert response.status_code == status.HTTP_200_OK

    def test_invalid_flutterwave_signature(self, sample_payment):
        client = Client()
        payload = {
            'status': 'successful',
            'data': {
                'tx_ref': sample_payment.reference,
                'id': '987654',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')

        response = client.post(
            '/payments/callback/flutterwave/',
            data=raw_body,
            content_type='application/json',
            HTTP_VERIF_HASH='invalid_hash',
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestWebhookReplayAttackPrevention:
    """Test protection against replay attacks"""

    def test_cannot_replay_old_event(self, sample_payment):
        """Test that replayed webhook events are detected as duplicates"""
        client = Client()
        payload = {
            'event': 'charge.success',
            'data': {
                'reference': sample_payment.reference,
                'id': '123456',
                'status': 'success',
            }
        }
        raw_body = json.dumps(payload).encode('utf-8')
        signature = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode('utf-8'),
            raw_body,
            hashlib.sha512
        ).hexdigest()

        response = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )
        assert response.status_code == status.HTTP_200_OK

        response = client.post(
            '/payments/callback/paystack/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )
        assert response.status_code == status.HTTP_200_OK

        event_count = WebhookEvent.objects.filter(duplicate=True).count()
        assert event_count >= 1
