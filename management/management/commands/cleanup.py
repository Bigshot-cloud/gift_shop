from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import logging

from cart.models import Cart
from payments.models import PaymentCallback

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Clean up old data from the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Number of days to keep data (default: 30)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        days = options['days']
        dry_run = options['dry_run']
        cutoff_date = timezone.now() - timedelta(days=days)

        self.stdout.write(f"Cleaning up data older than {days} days...")

        # Clean up old inactive carts
        old_carts = Cart.objects.filter(
            active=False,
            created_at__lt=cutoff_date
        )

        cart_count = old_carts.count()
        if dry_run:
            self.stdout.write(f"Would delete {cart_count} old carts")
        else:
            old_carts.delete()
            self.stdout.write(f"Deleted {cart_count} old carts")
            logger.info(f"Cleaned up {cart_count} old carts")

        # Clean up old payment callbacks (keep last 90 days)
        callback_cutoff = timezone.now() - timedelta(days=90)
        old_callbacks = PaymentCallback.objects.filter(
            created_at__lt=callback_cutoff
        )

        callback_count = old_callbacks.count()
        if dry_run:
            self.stdout.write(f"Would delete {callback_count} old payment callbacks")
        else:
            old_callbacks.delete()
            self.stdout.write(f"Deleted {callback_count} old payment callbacks")
            logger.info(f"Cleaned up {callback_count} old payment callbacks")

        self.stdout.write(self.style.SUCCESS("Cleanup completed successfully"))