from django.contrib import admin
from .models import HamperBuilder


@admin.register(HamperBuilder)
class HamperBuilderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'basket_type', 'ribbon', 'item_count', 'total_price', 'created_at')
    list_filter = ('basket_type', 'ribbon', 'created_at')
    search_fields = ('user__username', 'session_key')
    filter_horizontal = ('selected_items',)
    readonly_fields = ('created_at', 'updated_at')
