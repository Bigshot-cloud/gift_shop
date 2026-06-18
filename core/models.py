from django.db import models
from django.conf import settings
from django.utils import timezone


class SiteSetting(models.Model):
    site_name = models.CharField(max_length=120, default='Velvet & Vines')
    logo = models.ImageField(upload_to='site/', blank=True, null=True)
    support_email = models.EmailField(default='hello@velvetandvines.com')
    support_phone = models.CharField(max_length=32, default='+44 20 7946 0138')
    business_address = models.TextField(blank=True, default='')
    footer_text = models.TextField(blank=True, default='Luxury hampers tailored for your most important moments.')
    shipping_fee = models.DecimalField(max_digits=6, decimal_places=2, default=5.00)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00,
                                   help_text='Percentage to apply to the order subtotal')
    low_stock_threshold = models.PositiveIntegerField(default=5,
                                                      help_text='Threshold below which products are considered low stock')
    promotional_banner_active = models.BooleanField(default=False)
    promotional_banner_text = models.CharField(max_length=255, blank=True)
    promotional_banner_link = models.URLField(blank=True)
    social_facebook = models.URLField(blank=True)
    social_instagram = models.URLField(blank=True)
    social_twitter = models.URLField(blank=True)
    social_linkedin = models.URLField(blank=True)
    about_heading = models.CharField(max_length=255, blank=True, default='Crafting luxury gifting with intention.')
    about_intro = models.TextField(blank=True, default='Velvet & Vines blends premium craftsmanship, thoughtful presentation and beautiful ingredients into every hamper. We serve clients who expect elegant gifting for personal and corporate occasions.')
    about_description = models.TextField(blank=True, default='From artisan chocolates to signature wines, every hamper is curated for a seamless unboxing experience, wrapped with a handwritten note and refined finishes.')
    faq_heading = models.CharField(max_length=255, blank=True, default='Frequently asked questions')
    faq_subtitle = models.TextField(blank=True, default='Everything you need to know about our luxury hamper curation, delivery and personalised service.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site setting'
        verbose_name_plural = 'Site settings'

    def __str__(self):
        return self.site_name


class LegalPage(models.Model):
    PAGE_TYPES = [
        ('privacy_policy', 'Privacy Policy'),
        ('terms_conditions', 'Terms & Conditions'),
        ('cookie_policy', 'Cookie Policy'),
        ('refund_policy', 'Refund Policy'),
        ('shipping_policy', 'Shipping Policy'),
    ]

    page_type = models.CharField(max_length=20, choices=PAGE_TYPES, unique=True)
    title = models.CharField(max_length=200)
    content = models.TextField(help_text="Use HTML for formatting")
    is_active = models.BooleanField(default=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['page_type']
        verbose_name = 'Legal Page'
        verbose_name_plural = 'Legal Pages'

    def __str__(self):
        return self.get_page_type_display()

    def save(self, *args, **kwargs):
        # Update last_updated field
        self.last_updated = timezone.now()
        super().save(*args, **kwargs)


class FAQItem(models.Model):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-updated_at']
        verbose_name = 'FAQ item'
        verbose_name_plural = 'FAQ items'

    def __str__(self):
        return self.question


class NewsletterSubscription(models.Model):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)
    source = models.CharField(max_length=100, blank=True, help_text="Where the user subscribed from (e.g., footer, checkout)")

    class Meta:
        ordering = ['-subscribed_at']
        verbose_name = 'Newsletter Subscription'
        verbose_name_plural = 'Newsletter Subscriptions'

    def __str__(self):
        return f"{self.email} ({'Active' if self.is_active else 'Inactive'})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def unsubscribe(self):
        """Mark subscription as inactive"""
        from django.utils import timezone
        self.is_active = False
        self.unsubscribed_at = timezone.now()
        self.save()


class Coupon(models.Model):
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]

    code = models.CharField(max_length=20, unique=True, help_text="Coupon code (case-insensitive)")
    name = models.CharField(max_length=100, help_text="Internal name for the coupon")
    description = models.TextField(blank=True, help_text="Description shown to customers")

    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='percentage')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2, help_text="Discount amount (percentage or fixed)")

    minimum_order_value = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Minimum order value required")
    maximum_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Maximum discount amount (for percentage discounts)")

    usage_limit = models.PositiveIntegerField(default=0, help_text="Maximum number of uses (0 = unlimited)")
    usage_count = models.PositiveIntegerField(default=0, help_text="Current number of uses")

    user_limit = models.PositiveIntegerField(default=0, help_text="Maximum uses per user (0 = unlimited)")
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Coupon'
        verbose_name_plural = 'Coupons'

    def __str__(self):
        return f"{self.code} - {self.name}"

    def clean(self):
        if self.discount_type == 'percentage' and (self.discount_value < 0 or self.discount_value > 100):
            raise ValidationError("Percentage discount must be between 0 and 100")
        if self.discount_type == 'fixed' and self.discount_value < 0:
            raise ValidationError("Fixed discount cannot be negative")

    def is_valid(self, user=None, order_total=0):
        """Check if coupon is valid for use"""
        now = timezone.now()

        # Basic validations
        if not self.is_active:
            return False, "This coupon is not active"

        if self.valid_from and now < self.valid_from:
            return False, "This coupon is not yet valid"

        if self.valid_until and now > self.valid_until:
            return False, "This coupon has expired"

        if self.usage_limit > 0 and self.usage_count >= self.usage_limit:
            return False, "This coupon has reached its usage limit"

        if order_total < self.minimum_order_value:
            return False, f"Minimum order value of £{self.minimum_order_value} required"

        # User-specific validation
        if user and self.user_limit > 0:
            user_usage = CouponUsage.objects.filter(coupon=self, user=user).count()
            if user_usage >= self.user_limit:
                return False, f"You have already used this coupon {self.user_limit} time(s)"

        return True, "Valid coupon"

    def calculate_discount(self, order_total):
        """Calculate discount amount for given order total"""
        if self.discount_type == 'percentage':
            discount = (order_total * self.discount_value) / 100
            if self.maximum_discount and discount > self.maximum_discount:
                discount = self.maximum_discount
        else:  # fixed
            discount = self.discount_value

        # Ensure discount doesn't exceed order total
        return min(discount, order_total)

    def apply_coupon(self, user=None):
        """Mark coupon as used"""
        self.usage_count += 1
        self.save()

        # Track user usage if user provided
        if user:
            CouponUsage.objects.create(coupon=self, user=user)


class CouponUsage(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name='usages')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    session_key = models.CharField(max_length=40, blank=True, help_text="For anonymous users")
    order = models.ForeignKey('orders.Order', null=True, blank=True, on_delete=models.SET_NULL)
    used_at = models.DateTimeField(auto_now_add=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['-used_at']
        verbose_name = 'Coupon Usage'
        verbose_name_plural = 'Coupon Usages'

    def __str__(self):
        return f"{self.coupon.code} used by {self.user or 'Anonymous'} - £{self.discount_amount}"
