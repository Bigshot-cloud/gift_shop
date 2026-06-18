from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Count, Q, Sum
from django.utils import timezone
from .models import Payment, PaymentCallback, PaymentLog, WebhookEvent, PaymentReconciliationLog


class PaymentReconciliationLogInline(admin.TabularInline):
    model = PaymentReconciliationLog
    readonly_fields = ('previous_status', 'reconciled_status', 'result', 'created_at')
    extra = 0
    can_delete = False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'reference',
        'order',
        'user',
        'payment_method',
        'amount',
        'status_display',
        'last_verified_display',
        'created_at'
    ]
    list_filter = ['payment_method', 'status', 'created_at']
    search_fields = ['reference', 'transaction_id', 'order__order_number', 'user__email']
    readonly_fields = [
        'reference',
        'transaction_id',
        'payment_data',
        'created_at',
        'updated_at',
        'last_verified_at',
        'health_status'
    ]
    fieldsets = (
        ('Payment Info', {'fields': ('order', 'user', 'payment_method', 'amount', 'currency', 'reference')}),
        ('Status', {'fields': ('status', 'status_display', 'transaction_id')}),
        ('Verification', {'fields': ('last_verified_at', 'health_status')}),
        ('Data', {'fields': ('payment_data',)}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )
    inlines = [PaymentReconciliationLogInline]
    actions = ['retry_verification']

    def status_display(self, obj):
        colors = {
            'completed': 'green',
            'pending': 'orange',
            'failed': 'red',
            'cancelled': 'gray',
            'refunded': 'blue',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_display.short_description = 'Status'

    def last_verified_display(self, obj):
        if obj.last_verified_at:
            age = timezone.now() - obj.last_verified_at
            return f'{age.seconds // 60} minutes ago'
        return 'Never'
    last_verified_display.short_description = 'Last Verified'

    def health_status(self, obj):
        if obj.status == 'completed':
            return format_html('<span style="color: green;">✓ Verified</span>')
        if obj.last_verified_at and (timezone.now() - obj.last_verified_at).total_seconds() < 3600:
            return format_html('<span style="color: orange;">⚠ Pending verification</span>')
        return format_html('<span style="color: red;">✗ Unverified for 1+ hours</span>')
    health_status.short_description = 'Health'

    def retry_verification(self, request, queryset):
        from payments.tasks import verify_payment_status_task
        count = 0
        for payment in queryset:
            verify_payment_status_task.delay(payment.reference)
            count += 1
        self.message_user(request, f'Queued {count} payments for verification')
    retry_verification.short_description = 'Retry verification for selected payments'

    def changelist_view(self, request, extra_context=None):
        today = timezone.now().date()
        extra_context = extra_context or {}
        extra_context['payment_stats'] = {
            'total_today': Payment.objects.filter(created_at__date=today).count(),
            'completed_today': Payment.objects.filter(
                created_at__date=today,
                status='completed'
            ).count(),
            'failed_today': Payment.objects.filter(
                created_at__date=today,
                status='failed'
            ).count(),
            'total_revenue_today': Payment.objects.filter(
                created_at__date=today,
                status='completed'
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
        }
        return super().changelist_view(request, extra_context)


@admin.register(PaymentCallback)
class PaymentCallbackAdmin(admin.ModelAdmin):
    list_display = ['payment', 'provider', 'event_type', 'processed', 'created_at']
    list_filter = ['provider', 'processed', 'created_at']
    search_fields = ['payment__reference', 'event_id']
    readonly_fields = ['payment', 'provider', 'event_id', 'event_type', 'callback_data', 'headers', 'processed', 'created_at']


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ['provider', 'event_type', 'event_id', 'reference', 'payment', 'processed', 'duplicate', 'created_at']
    list_filter = ['provider', 'processed', 'duplicate', 'created_at']
    search_fields = ['event_id', 'reference', 'payment__reference']
    readonly_fields = ['provider', 'event_id', 'event_type', 'reference', 'payment', 'payload', 'headers', 'duplicate', 'processed', 'created_at', 'processed_at']


@admin.register(PaymentReconciliationLog)
class PaymentReconciliationLogAdmin(admin.ModelAdmin):
    list_display = [
        'reference',
        'provider',
        'previous_status',
        'reconciled_status',
        'result_display',
        'created_at'
    ]
    list_filter = ['provider', 'result', 'created_at']
    search_fields = ['reference', 'payment__reference']
    readonly_fields = ['payment', 'provider', 'reference', 'previous_status', 'reconciled_status', 'result', 'details', 'created_at']

    def result_display(self, obj):
        if obj.result == 'matched':
            return format_html('<span style="color: green;">✓ Matched</span>')
        if obj.result == 'corrected':
            return format_html('<span style="color: orange;">⚠ Corrected</span>')
        return format_html('<span style="color: gray;">{}</span>', obj.result)
    result_display.short_description = 'Result'
