from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Category, Product, ProductImage, ProductReview, InventoryLog


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    readonly_fields = ('image_preview',)
    fields = ('image', 'alt_text', 'image_preview')

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height: 60px; border-radius: 4px;" />', obj.image.url)
        return 'No image'
    image_preview.short_description = 'Preview'


class ProductReviewInline(admin.TabularInline):
    model = ProductReview
    extra = 0
    readonly_fields = ('user', 'rating', 'comment', 'created_at')
    can_delete = False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'product_count', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'current_price_display', 'stock_status', 'featured_badge', 'created_at')
    list_filter = ('category', 'featured', 'created_at', 'stock')
    search_fields = ('name', 'short_description', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('image_preview', 'created_at')
    inlines = [ProductImageInline, ProductReviewInline]
    actions = ['mark_as_featured', 'mark_as_not_featured', 'update_stock']
    list_per_page = 25

    fieldsets = (
        (None, {'fields': ('category', 'name', 'slug')}),
        ('Description', {'fields': ('short_description', 'description')}),
        ('Pricing & Stock', {'fields': ('price', 'sale_price', 'stock', 'featured')}),
        ('Images', {'fields': ('image', 'image_preview')}),
        ('Timestamps', {'fields': ('created_at',), 'classes': ('collapse',)}),
    )

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height: 80px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />', obj.image.url)
        return 'No image'
    image_preview.short_description = 'Main Image Preview'

    def current_price_display(self, obj):
        if obj.sale_price and obj.sale_price < obj.price:
            return format_html(
                '£{} <small class="text-muted"><s>£{}</s></small>',
                obj.sale_price, obj.price
            )
        return f'£{obj.price}'
    current_price_display.short_description = 'Price'
    current_price_display.admin_order_field = 'price'

    def stock_status(self, obj):
        if obj.stock == 0:
            return format_html('<span class="badge bg-danger">Out of Stock</span>')
        elif obj.stock <= 5:
            return format_html('<span class="badge bg-warning text-dark">Low ({})</span>', obj.stock)
        else:
            return format_html('<span class="badge bg-success">In Stock ({})</span>', obj.stock)
    stock_status.short_description = 'Stock Status'
    stock_status.admin_order_field = 'stock'

    def featured_badge(self, obj):
        if obj.featured:
            return format_html('<span class="badge bg-primary">Featured</span>')
        return ''
    featured_badge.short_description = 'Featured'
    featured_badge.admin_order_field = 'featured'

    def mark_as_featured(self, request, queryset):
        updated = queryset.update(featured=True)
        self.message_user(request, f'{updated} product(s) marked as featured.')
    mark_as_featured.short_description = 'Mark selected products as featured'

    def mark_as_not_featured(self, request, queryset):
        updated = queryset.update(featured=False)
        self.message_user(request, f'{updated} product(s) unmarked as featured.')
    mark_as_not_featured.short_description = 'Remove featured status from selected products'

    def update_stock(self, request, queryset):
        # This would typically open a form to update stock
        self.message_user(request, 'Stock update functionality would open a form here.')
    update_stock.short_description = 'Update stock for selected products'


@admin.register(InventoryLog)
class InventoryLogAdmin(admin.ModelAdmin):
    list_display = ('product_link', 'action', 'quantity_change', 'remaining_stock', 'order_link', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('product__name', 'order__order_number')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

    def product_link(self, obj):
        url = reverse('admin:shop_product_change', args=[obj.product.id])
        return format_html('<a href="{}">{}</a>', url, obj.product.name)
    product_link.short_description = 'Product'
    product_link.admin_order_field = 'product__name'

    def order_link(self, obj):
        if obj.order:
            url = reverse('admin:orders_order_change', args=[obj.order.id])
            return format_html('<a href="{}">{}</a>', url, obj.order.order_number)
        return '-'
    order_link.short_description = 'Order'

    def quantity_change(self, obj):
        if obj.action == 'added':
            return format_html('<span class="text-success">+{}</span>', obj.quantity)
        elif obj.action == 'removed':
            return format_html('<span class="text-danger">-{}</span>', obj.quantity)
        return obj.quantity
    quantity_change.short_description = 'Change'


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ('product_link', 'user_link', 'rating_display', 'comment_preview', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('product__name', 'user__username', 'comment')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

    def product_link(self, obj):
        url = reverse('admin:shop_product_change', args=[obj.product.id])
        return format_html('<a href="{}">{}</a>', url, obj.product.name)
    product_link.short_description = 'Product'
    product_link.admin_order_field = 'product__name'

    def user_link(self, obj):
        url = reverse('admin:auth_user_change', args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.get_full_name() or obj.user.username)
    user_link.short_description = 'User'
    user_link.admin_order_field = 'user__username'

    def rating_display(self, obj):
        stars = '★' * obj.rating + '☆' * (5 - obj.rating)
        return format_html('<span style="color: #ffc107; font-size: 14px;">{}</span> ({})', stars, obj.rating)
    rating_display.short_description = 'Rating'

    def comment_preview(self, obj):
        if len(obj.comment) > 50:
            return obj.comment[:50] + '...'
        return obj.comment
    comment_preview.short_description = 'Comment'
