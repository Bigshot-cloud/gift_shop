from django.conf import settings
from django.db import models
from django.urls import reverse


class DeliveryAddress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=32)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Delivery address'
        verbose_name_plural = 'Delivery addresses'

    def __str__(self):
        return f'{self.full_name} — {self.address}'


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('credit_card', 'Credit Card'),
        ('mobile_money', 'Mobile Money'),
        ('pay_on_delivery', 'Pay on Delivery'),
    ]

    ORDER_TYPE_CHOICES = [
        ('standard', 'Standard order'),
        ('preorder', 'Preorder'),
        ('reservation', 'Reservation'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    order_number = models.CharField(max_length=32, unique=True, blank=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=24, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=24, choices=PAYMENT_METHOD_CHOICES, default='credit_card')
    order_type = models.CharField(max_length=24, choices=ORDER_TYPE_CHOICES, default='standard')
    delivery_address = models.ForeignKey(DeliveryAddress, null=True, blank=True, on_delete=models.SET_NULL)
    coupon = models.ForeignKey('core.Coupon', null=True, blank=True, on_delete=models.SET_NULL)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['payment_status']),
            models.Index(fields=['order_number']),
        ]

    def __str__(self):
        return self.order_number or f'Order {self.pk}'

    @property
    def can_be_cancelled(self):
        return self.status in ['pending', 'processing']

    @property
    def can_accept_feedback(self):
        return self.status == 'completed'

    def get_absolute_url(self):
        return reverse('orders:detail', kwargs={'pk': self.pk})

    def save(self, *args, **kwargs):
        self.total = self.subtotal - self.discount_amount + self.delivery_fee
        if not self.order_number:
            # Save first to get primary key
            super().save(*args, **kwargs)
            self.order_number = f'MP-{self.pk:06d}'
            # Save again with order number
            super().save(update_fields=['order_number'])
        else:
            super().save(*args, **kwargs)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey('shop.Product', on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Order item'
        verbose_name_plural = 'Order items'

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'

    @property
    def total_price(self):
        if self.price is None:
            return 0
        return self.price * self.quantity


class OrderFeedback(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    order = models.ForeignKey(Order, related_name='feedbacks', on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    rating = models.IntegerField(choices=RATING_CHOICES, default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.rating} stars for {self.order.order_number}'
