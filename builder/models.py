from django.conf import settings
from django.db import models


class HamperBuilder(models.Model):
    BASKET_CHOICES = [
        ('wicker', 'Wicker Classic'),
        ('velvet', 'Velvet Box'),
        ('rustic', 'Rustic Crate'),
    ]

    RIBBON_CHOICES = [
        ('gold', 'Gold Ribbon'),
        ('blush', 'Blush Satin'),
        ('burgundy', 'Velvet Burgundy'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    session_key = models.CharField(max_length=40, blank=True, null=True, db_index=True)
    basket_type = models.CharField(max_length=32, choices=BASKET_CHOICES, default='wicker')
    selected_items = models.ManyToManyField('shop.Product', blank=True, related_name='hamper_builders')
    ribbon = models.CharField(max_length=32, choices=RIBBON_CHOICES, default='gold')
    custom_message = models.TextField(blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Hamper builder'
        verbose_name_plural = 'Hamper builders'

    def __str__(self):
        return f'Hamper builder ({self.user or self.session_key})'

    @property
    def item_count(self):
        return self.selected_items.count()
