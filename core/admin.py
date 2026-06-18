from django.contrib import admin
from .models import FAQItem, SiteSetting, LegalPage, NewsletterSubscription, Coupon, CouponUsage


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = (
        'site_name',
        'support_email',
        'support_phone',
        'shipping_fee',
        'tax_rate',
        'low_stock_threshold',
        'promotional_banner_active',
        'updated_at',
    )
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Core', {
            'fields': ('site_name', 'logo', 'business_address', 'support_email', 'support_phone', 'footer_text')
        }),
        ('Shipping & Taxes', {
            'fields': ('shipping_fee', 'tax_rate', 'low_stock_threshold')
        }),
        ('Promotions', {
            'fields': ('promotional_banner_active', 'promotional_banner_text', 'promotional_banner_link')
        }),
        ('About Page', {
            'fields': ('about_heading', 'about_intro', 'about_description')
        }),
        ('FAQ Page', {
            'fields': ('faq_heading', 'faq_subtitle')
        }),
        ('Social Links', {
            'fields': ('social_facebook', 'social_instagram', 'social_twitter', 'social_linkedin')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(FAQItem)
class FAQItemAdmin(admin.ModelAdmin):
    list_display = ('question', 'is_active', 'order', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('question', 'answer')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('FAQ Content', {
            'fields': ('question', 'answer', 'order', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(LegalPage)
class LegalPageAdmin(admin.ModelAdmin):
    list_display = ('get_page_type_display', 'title', 'is_active', 'last_updated')
    list_filter = ('page_type', 'is_active', 'last_updated')
    search_fields = ('title', 'content')
    readonly_fields = ('created_at', 'last_updated')

    fieldsets = (
        ('Page Information', {
            'fields': ('page_type', 'title', 'is_active')
        }),
        ('Content', {
            'fields': ('content',),
            'classes': ('wide',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_updated')
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # Make page_type read-only if editing existing page
        if obj:
            form.base_fields['page_type'].disabled = True
        return form


@admin.register(NewsletterSubscription)
class NewsletterSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('email', 'full_name', 'is_active', 'source', 'subscribed_at', 'unsubscribed_at')
    list_filter = ('is_active', 'source', 'subscribed_at', 'unsubscribed_at')
    search_fields = ('email', 'first_name', 'last_name')
    readonly_fields = ('subscribed_at', 'unsubscribed_at')
    actions = ['mark_as_active', 'mark_as_inactive']

    fieldsets = (
        ('Contact Information', {
            'fields': ('email', 'first_name', 'last_name')
        }),
        ('Subscription Status', {
            'fields': ('is_active', 'source')
        }),
        ('Timestamps', {
            'fields': ('subscribed_at', 'unsubscribed_at')
        }),
    )

    def mark_as_active(self, request, queryset):
        queryset.update(is_active=True, unsubscribed_at=None)
        self.message_user(request, f"{queryset.count()} subscriptions marked as active.")
    mark_as_active.short_description = "Mark selected subscriptions as active"

    def mark_as_inactive(self, request, queryset):
        from django.utils import timezone
        queryset.update(is_active=False, unsubscribed_at=timezone.now())
        self.message_user(request, f"{queryset.count()} subscriptions marked as inactive.")
    mark_as_inactive.short_description = "Mark selected subscriptions as inactive"


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'discount_type', 'discount_value', 'usage_count', 'usage_limit', 'is_active', 'valid_until']
    list_filter = ['discount_type', 'is_active', 'valid_from', 'valid_until']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['usage_count', 'created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'description')
        }),
        ('Discount Settings', {
            'fields': ('discount_type', 'discount_value', 'maximum_discount')
        }),
        ('Usage Restrictions', {
            'fields': ('minimum_order_value', 'usage_limit', 'user_limit')
        }),
        ('Validity Period', {
            'fields': ('valid_from', 'valid_until')
        }),
        ('Status', {
            'fields': ('is_active', 'usage_count', 'created_at', 'updated_at')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related()


@admin.register(CouponUsage)
class CouponUsageAdmin(admin.ModelAdmin):
    list_display = ['coupon', 'user', 'discount_amount', 'used_at']
    list_filter = ['used_at', 'coupon']
    search_fields = ['coupon__code', 'user__email', 'session_key']
    readonly_fields = ['coupon', 'user', 'session_key', 'order', 'used_at', 'discount_amount']

    def has_add_permission(self, request):
        return False  # Coupon usage should only be created automatically

    def has_change_permission(self, request, obj=None):
        return False  # Coupon usage should be read-only
