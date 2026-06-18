from django.contrib import admin
from django.contrib.admin.sites import AdminSite
from django.urls import path
from django.template.response import TemplateResponse
from django.utils.translation import gettext_lazy as _
from django.db.models import Count, Sum, Avg
from django.db.models.functions import TruncDate
from orders.models import Order
from payments.models import Payment
from shop.models import Product
from django.contrib.auth.models import User


def dashboard_view(request):
    # Key metrics for dashboard
    total_orders = Order.objects.count()
    total_revenue = Order.objects.filter(payment_status='paid').aggregate(
        total=Sum('total')
    )['total'] or 0

    pending_orders = Order.objects.filter(status__in=['pending', 'processing']).count()
    completed_orders = Order.objects.filter(status='completed').count()

    total_products = Product.objects.count()
    low_stock_products = Product.objects.filter(stock__lte=5).count()

    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:5]
    recent_payments = Payment.objects.select_related('order', 'user').order_by('-created_at')[:5]

    # Sales chart data (last 7 days)
    seven_days_ago = request.GET.get('days', 7)
    sales_data = (
        Order.objects.filter(
            created_at__gte=TruncDate('created_at') - 7,
            payment_status='paid'
        )
        .annotate(date=TruncDate('created_at'))
        .values('date')
        .annotate(total_sales=Sum('total'))
        .order_by('date')
    )

    context = {
        'title': _('Dashboard'),
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'recent_payments': recent_payments,
        'sales_data': list(sales_data),
    }

    return TemplateResponse(request, 'admin/dashboard.html', context)


class MrsPriddyAdminSite(AdminSite):
    site_header = _("Mrs Priddy Administration")
    site_title = _("Mrs Priddy Admin Portal")
    index_title = _("Welcome to Mrs Priddy Admin Dashboard")
    site_url = None

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_view(dashboard_view), name='dashboard'),
        ]
        return custom_urls + urls


# Create the custom admin site
admin_site = MrsPriddyAdminSite(name='mrspriddy_admin')

# Register built-in Django models
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.contrib.auth.models import User, Group

admin_site.register(User, UserAdmin)
admin_site.register(Group, GroupAdmin)

# Register all existing models with the custom admin site
from django.apps import apps

# Get all models from installed apps
for app_config in apps.get_app_configs():
    if app_config.name in ['django.contrib.auth', 'django.contrib.contenttypes',
                          'django.contrib.sessions', 'django.contrib.messages',
                          'django.contrib.staticfiles', 'django.contrib.admin',
                          'django.contrib.sitemaps', 'corsheaders', 'rest_framework',
                          'rest_framework.authtoken']:
        continue

    try:
        admin_module = __import__(f'{app_config.name}.admin', fromlist=[''])
        if hasattr(admin_module, 'admin'):
            # Re-register models with the custom admin site
            for model in app_config.get_models():
                if admin.site._registry.get(model):
                    admin_class = admin.site._registry[model].__class__
                    admin_site.register(model, admin_class)
    except ImportError:
        pass

# Override the default admin site
admin.site = admin_site