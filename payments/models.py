import uuid
from django.db import models
from django.conf import settings


class Payment(models.Model):
    """Payment transaction model"""
    PAYMENT_METHODS = [
        ('paystack', 'Paystack'),
        ('flutterwave', 'Flutterwave'),
        ('mobile_money', 'Mobile Money'),
    ]

    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]

    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='payment')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='GBP')
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    transaction_id = models.CharField(max_length=255, blank=True, null=True)
    reference = models.CharField(max_length=255, unique=True)
    payment_data = models.JSONField(blank=True, null=True)  # Store provider response
    last_verified_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Payment {self.reference} - {self.status}"

    @property
    def is_successful(self):
        return self.status == 'completed'


class PaymentCallback(models.Model):
    """Store payment provider callbacks for audit"""
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='callbacks')
    provider = models.CharField(max_length=20, choices=Payment.PAYMENT_METHODS, blank=True, null=True)
    event_id = models.CharField(max_length=255, blank=True, null=True)
    event_type = models.CharField(max_length=100, blank=True, null=True)
    callback_data = models.JSONField()
    headers = models.JSONField(blank=True, null=True)
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['provider', 'event_id']),
        ]

    def __str__(self):
        return f"Callback for {self.payment.reference}"


class PaymentLog(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='logs')
    event = models.CharField(max_length=100)
    message = models.TextField(blank=True)
    details = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Log for {self.payment.reference} - {self.event}"


class WebhookEvent(models.Model):
    PROVIDER_CHOICES = [
        ('paystack', 'Paystack'),
        ('flutterwave', 'Flutterwave'),
        ('mobile_money', 'Mobile Money'),
    ]

    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    event_id = models.CharField(max_length=255)
    event_type = models.CharField(max_length=100, blank=True, null=True)
    reference = models.CharField(max_length=255, blank=True, null=True)
    payment = models.ForeignKey(Payment, null=True, blank=True, on_delete=models.SET_NULL, related_name='webhook_events')
    payload = models.JSONField()
    headers = models.JSONField(blank=True, null=True)
    duplicate = models.BooleanField(default=False)
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Webhook {self.provider} {self.event_type} ({self.event_id})"


class PaymentReconciliationLog(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='reconciliation_logs')
    provider = models.CharField(max_length=20, choices=Payment.PAYMENT_METHODS)
    reference = models.CharField(max_length=255)
    previous_status = models.CharField(max_length=20)
    reconciled_status = models.CharField(max_length=20)
    result = models.CharField(max_length=100)
    details = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Reconcile {self.reference} -> {self.reconciled_status}"
