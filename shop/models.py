from django.db import models
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('shop:shop') + f'?category={self.slug}'


class Product(models.Model):
    category = models.ForeignKey(Category, related_name='products', on_delete=models.PROTECT)
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=180, unique=True)
    description = models.TextField()
    short_description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    stock = models.PositiveIntegerField(default=0)
    featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    image = models.ImageField(upload_to='products/main/')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-featured', '-created_at', 'name']
        indexes = [
            models.Index(fields=['featured', '-created_at']),
            models.Index(fields=['category', 'stock']),
            models.Index(fields=['price']),
            models.Index(fields=['slug']),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('shop:product_detail', kwargs={'slug': self.slug})

    LOW_STOCK_THRESHOLD = 5

    @property
    def current_price(self):
        return self.sale_price if self.sale_price else self.price

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def low_stock(self):
        try:
            from core.models import SiteSetting
            settings = SiteSetting.objects.order_by('-updated_at').first()
            threshold = settings.low_stock_threshold if settings else self.LOW_STOCK_THRESHOLD
        except Exception:
            threshold = self.LOW_STOCK_THRESHOLD
        return self.stock <= threshold

    @property
    def average_rating(self):
        ratings = self.reviews.values_list('rating', flat=True)
        if not ratings:
            return 0
        return sum(ratings) / len(ratings)


class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name='gallery_images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='products/gallery/')
    alt_text = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f'Gallery image for {self.product.name}'


class ProductReview(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    product = models.ForeignKey(Product, related_name='reviews', on_delete=models.CASCADE)
    rating = models.IntegerField(choices=RATING_CHOICES, default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.rating} stars for {self.product.name}'


class InventoryLog(models.Model):
    ACTION_CHOICES = [
        ('sale', 'Sale'),
        ('restock', 'Restock'),
        ('reservation', 'Reservation'),
        ('release', 'Release'),
    ]
    product = models.ForeignKey(Product, related_name='inventory_logs', on_delete=models.CASCADE)
    order = models.ForeignKey('orders.Order', null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    quantity = models.IntegerField()
    remaining_stock = models.PositiveIntegerField()
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_action_display()} {self.quantity} for {self.product.name}'
