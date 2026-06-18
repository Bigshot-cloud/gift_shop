from django.core.management.base import BaseCommand
from django.db.models import Count, Sum, Avg
from django.utils import timezone
from datetime import timedelta

from orders.models import Order
from shop.models import Product


class Command(BaseCommand):
    help = 'Generate a sales report for the store'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Number of days to include in the report',
        )

    def handle(self, *args, **options):
        days = options['days']
        cutoff = timezone.now() - timedelta(days=days)
        orders = Order.objects.filter(created_at__gte=cutoff, status__in=['completed', 'processing'])

        order_count = orders.count()
        total_revenue = orders.aggregate(total=Sum('total'))['total'] or 0
        average_order_value = orders.aggregate(avg=Avg('total'))['avg'] or 0

        top_products = Product.objects.filter(orderitem__order__in=orders)
        top_products = top_products.annotate(quantity_sold=Sum('orderitem__quantity')).order_by('-quantity_sold')[:5]

        self.stdout.write(self.style.MIGRATE_HEADING(f'Sales Report - Last {days} Days'))
        self.stdout.write(f'Orders: {order_count}')
        self.stdout.write(f'Total Revenue: £{total_revenue:.2f}')
        self.stdout.write(f'Average Order Value: £{average_order_value:.2f}')

        self.stdout.write(self.style.MIGRATE_LABEL('Top Products:'))
        for product in top_products:
            self.stdout.write(f' - {product.name}: {product.quantity_sold or 0}')

        low_stock_products = Product.objects.filter(stock__lte=Product.LOW_STOCK_THRESHOLD).order_by('stock')[:10]
        self.stdout.write(self.style.WARNING('Low Stock Products:'))
        for product in low_stock_products:
            self.stdout.write(f' - {product.name}: {product.stock} remaining')
