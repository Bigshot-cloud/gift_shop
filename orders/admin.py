from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import DeliveryAddress, Order, OrderItem, OrderFeedback


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ('product', 'quantity', 'price', 'get_product_link')
    extra = 0
    can_delete = False

    def get_product_link(self, obj):
        if obj.product:
            url = reverse('admin:shop_product_change', args=[obj.product.id])
            return format_html('<a href="{}" target="_blank">{}</a>', url, obj.product.name)
        return '-'
    get_product_link.short_description = 'Product'


@admin.register(DeliveryAddress)
class DeliveryAddressAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'city', 'region', 'created_at')
    search_fields = ('full_name', 'phone', 'address', 'city', 'region')
    list_filter = ('city', 'region', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'get_customer', 'get_order_type_badge', 'get_payment_method_badge', 'get_status_badge', 'get_payment_badge',
                   'subtotal', 'delivery_fee', 'total', 'created_at')
    list_filter = ('status', 'payment_status', 'payment_method', 'order_type', 'created_at', 'updated_at')
    search_fields = ('order_number', 'user__username', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('order_number', 'created_at', 'updated_at', 'get_order_items_summary')
    inlines = [OrderItemInline]
    actions = ['mark_as_processing', 'mark_as_completed', 'mark_as_cancelled', 'export_orders_csv']
    list_per_page = 25

    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'user', 'order_type', 'payment_method', 'status', 'payment_status')
        }),
        ('Pricing', {
            'fields': ('subtotal', 'delivery_fee', 'total')
        }),
        ('Delivery', {
            'fields': ('delivery_address',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_customer(self, obj):
        if obj.user:
            url = reverse('admin:auth_user_change', args=[obj.user.id])
            return format_html('<a href="{}">{}</a>', url, obj.user.get_full_name() or obj.user.username)
        return 'Guest'
    get_customer.short_description = 'Customer'
    get_customer.admin_order_field = 'user__username'

    def get_order_type_badge(self, obj):
        colors = {
            'standard': 'secondary',
            'preorder': 'info',
            'reservation': 'warning',
        }
        color = colors.get(obj.order_type, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color, obj.get_order_type_display()
        )
    get_order_type_badge.short_description = 'Order type'
    get_order_type_badge.admin_order_field = 'order_type'

    def get_payment_method_badge(self, obj):
        colors = {
            'credit_card': 'info',
            'mobile_money': 'warning',
            'pay_on_delivery': 'secondary',
        }
        color = colors.get(obj.payment_method, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color, obj.get_payment_method_display()
        )
    get_payment_method_badge.short_description = 'Payment method'
    get_payment_method_badge.admin_order_field = 'payment_method'

    def get_status_badge(self, obj):
        colors = {
            'pending': 'warning',
            'processing': 'info',
            'completed': 'success',
            'cancelled': 'danger',
            'shipped': 'primary',
        }
        color = colors.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color, obj.status.title()
        )
    get_status_badge.short_description = 'Status'
    get_status_badge.admin_order_field = 'status'

    def get_payment_badge(self, obj):
        colors = {
            'pending': 'warning',
            'paid': 'success',
            'failed': 'danger',
            'refunded': 'info',
        }
        color = colors.get(obj.payment_status, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color, obj.payment_status.title()
        )
    get_payment_badge.short_description = 'Payment'
    get_payment_badge.admin_order_field = 'payment_status'

    def get_order_items_summary(self, obj):
        items = obj.orderitem_set.all()
        summary = []
        for item in items:
            summary.append(f"{item.product.name} (x{item.quantity}) - £{item.total_price}")
        return format_html('<br>'.join(summary))
    get_order_items_summary.short_description = 'Order Items'

    def mark_as_processing(self, request, queryset):
        updated = queryset.update(status='processing')
        self.message_user(request, f'{updated} order(s) marked as processing.')
    mark_as_processing.short_description = 'Mark selected orders as processing'

    def mark_as_completed(self, request, queryset):
        updated = queryset.update(status='completed', payment_status='paid')
        self.message_user(request, f'{updated} order(s) marked as completed.')
    mark_as_completed.short_description = 'Mark selected orders as completed'

    def mark_as_cancelled(self, request, queryset):
        updated = queryset.update(status='cancelled')
        self.message_user(request, f'{updated} order(s) marked as cancelled.')
    mark_as_cancelled.short_description = 'Mark selected orders as cancelled'

    def export_orders_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=orders_export.csv'

        writer = csv.writer(response)
        writer.writerow(['Order Number', 'Customer', 'Status', 'Payment Status', 'Subtotal', 'Delivery Fee', 'Total', 'Created At'])
        for order in queryset:
            writer.writerow([
                order.order_number,
                order.user.get_full_name() if order.user else 'Guest',
                order.status,
                order.payment_status,
                order.subtotal,
                order.delivery_fee,
                order.total,
                order.created_at,
            ])
        return response
    export_orders_csv.short_description = 'Export selected orders to CSV'


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'price', 'total_price')
    search_fields = ('order__order_number', 'product__name')
    list_filter = ('product__category',)
    readonly_fields = ('total_price',)


@admin.register(OrderFeedback)
class OrderFeedbackAdmin(admin.ModelAdmin):
    list_display = ('order', 'user', 'rating', 'created_at')
    search_fields = ('order__order_number', 'user__username', 'user__email')
    list_filter = ('rating', 'created_at')
    readonly_fields = ('created_at',)
