from django.contrib import admin
from .models import Payment, PaymentCallback, PaymentLog, WebhookEvent, PaymentReconciliationLog


class PaymentLogInline(admin.TabularInline):
    model = PaymentLog
    readonly_fields = ('event', 'message', 'details', 'created_at')
    extra = 0
    can_delete = False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['reference', 'order', 'user', 'payment_method', 'amount', 'status', 'created_at']
    list_filter = ['payment_method', 'status', 'created_at']
    search_fields = ['reference', 'transaction_id', 'order__order_number', 'user__email']
    readonly_fields = ['reference', 'transaction_id', 'payment_data', 'created_at', 'updated_at', 'last_verified_at']
    inlines = [PaymentLogInline]


@admin.register(PaymentCallback)
class PaymentCallbackAdmin(admin.ModelAdmin):
    list_display = ['payment', 'provider', 'event_type', 'processed', 'created_at']
    list_filter = ['provider', 'processed', 'created_at']
    search_fields = ['payment__reference', 'event_id']
    readonly_fields = ['payment', 'provider', 'event_id', 'event_type', 'callback_data', 'headers', 'processed', 'created_at']


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ['provider', 'event_type', 'event_id', 'reference', 'payment', 'processed', 'created_at']
    list_filter = ['provider', 'processed', 'created_at']
    search_fields = ['event_id', 'reference', 'payment__reference']
    readonly_fields = ['provider', 'event_id', 'event_type', 'reference', 'payment', 'payload', 'headers', 'duplicate', 'processed', 'created_at', 'processed_at']


@admin.register(PaymentReconciliationLog)
class PaymentReconciliationLogAdmin(admin.ModelAdmin):
    list_display = ['reference', 'provider', 'previous_status', 'reconciled_status', 'result', 'created_at']
    list_filter = ['provider', 'created_at']
    search_fields = ['reference', 'payment__reference']
    readonly_fields = ['payment', 'provider', 'reference', 'previous_status', 'reconciled_status', 'result', 'details', 'created_at']
