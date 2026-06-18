from django.core.management.base import BaseCommand
from payments.services import reconcile_all_payments


class Command(BaseCommand):
    help = 'Run payment reconciliation across pending and recent payment transactions.'

    def handle(self, *args, **options):
        self.stdout.write('Starting payment reconciliation...')
        reconciled = reconcile_all_payments()
        self.stdout.write(self.style.SUCCESS(f'Reconciled {len(reconciled)} payment(s).'))
        for entry in reconciled:
            self.stdout.write(f"- {entry['reference']}: {entry['status']} -> {entry['status']}")
        self.stdout.write(self.style.SUCCESS('Payment reconciliation complete.'))
