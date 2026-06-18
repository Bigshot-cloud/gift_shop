from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Count, Q, Sum
from payments.models import Payment, PaymentReconciliationLog, WebhookEvent
from orders.models import Order
import json
from datetime import timedelta


class Command(BaseCommand):
    help = 'Generate operational reconciliation summary report'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=1,
            help='Number of days to analyze (default: 1)'
        )
        parser.add_argument(
            '--format',
            choices=['json', 'text'],
            default='text',
            help='Output format (default: text)'
        )

    def handle(self, *args, **options):
        days = options['days']
        format_type = options['format']

        cutoff_date = timezone.now() - timedelta(days=days)

        report = self.generate_report(cutoff_date)

        if format_type == 'json':
            self.stdout.write(json.dumps(report, indent=2, default=str))
        else:
            self.output_text_report(report)

    def generate_report(self, cutoff_date):
        """Generate comprehensive reconciliation report"""
        payments = Payment.objects.filter(created_at__gte=cutoff_date)
        webhooks = WebhookEvent.objects.filter(created_at__gte=cutoff_date)
        reconciliation_logs = PaymentReconciliationLog.objects.filter(created_at__gte=cutoff_date)

        return {
            'generated_at': timezone.now().isoformat(),
            'period': {
                'start': cutoff_date.isoformat(),
                'end': timezone.now().isoformat(),
            },
            'payment_summary': {
                'total_payments': payments.count(),
                'completed': payments.filter(status='completed').count(),
                'pending': payments.filter(status='pending').count(),
                'failed': payments.filter(status='failed').count(),
                'cancelled': payments.filter(status='cancelled').count(),
                'total_amount': float(payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0),
            },
            'webhook_summary': {
                'total_events': webhooks.count(),
                'processed': webhooks.filter(processed=True).count(),
                'unprocessed': webhooks.filter(processed=False).count(),
                'duplicates': webhooks.filter(duplicate=True).count(),
            },
            'reconciliation_summary': {
                'total_reconciliations': reconciliation_logs.count(),
                'matched': reconciliation_logs.filter(result='matched').count(),
                'corrected': reconciliation_logs.filter(result='corrected').count(),
                'failed': reconciliation_logs.filter(result='failed').count(),
            },
            'health_metrics': self.calculate_health_metrics(payments, webhooks),
        }

    def calculate_health_metrics(self, payments, webhooks):
        """Calculate operational health metrics"""
        total_payments = payments.count()
        completed_payments = payments.filter(status='completed').count()
        success_rate = (completed_payments / total_payments * 100) if total_payments > 0 else 0

        unprocessed_webhooks = webhooks.filter(processed=False).count()
        duplicate_webhooks = webhooks.filter(duplicate=True).count()

        pending_threshold = 1800  # 30 minutes
        overdue_pending = payments.filter(
            status='pending',
            created_at__lt=timezone.now() - timedelta(seconds=pending_threshold)
        ).count()

        return {
            'success_rate_percent': round(success_rate, 2),
            'unprocessed_webhooks': unprocessed_webhooks,
            'duplicate_webhooks_detected': duplicate_webhooks,
            'overdue_pending_payments': overdue_pending,
            'health_status': self.determine_health_status(
                success_rate, unprocessed_webhooks, overdue_pending
            ),
        }

    def determine_health_status(self, success_rate, unprocessed_webhooks, overdue_pending):
        """Determine overall system health status"""
        if success_rate < 90 or unprocessed_webhooks > 10 or overdue_pending > 5:
            return 'CRITICAL'
        if success_rate < 95 or unprocessed_webhooks > 5 or overdue_pending > 2:
            return 'WARNING'
        return 'HEALTHY'

    def output_text_report(self, report):
        """Output report in readable text format"""
        self.stdout.write('\n' + '=' * 60)
        self.stdout.write('OPERATIONAL RECONCILIATION REPORT')
        self.stdout.write('=' * 60)
        self.stdout.write(f"\nGenerated: {report['generated_at']}")
        self.stdout.write(f"Period: {report['period']['start']} to {report['period']['end']}\n")

        self.stdout.write('PAYMENT SUMMARY:')
        self.stdout.write('-' * 40)
        ps = report['payment_summary']
        self.stdout.write(f"  Total Payments: {ps['total_payments']}")
        self.stdout.write(f"  Completed: {ps['completed']}")
        self.stdout.write(f"  Pending: {ps['pending']}")
        self.stdout.write(f"  Failed: {ps['failed']}")
        self.stdout.write(f"  Cancelled: {ps['cancelled']}")
        self.stdout.write(f"  Total Revenue: £{ps['total_amount']:.2f}\n")

        self.stdout.write('WEBHOOK SUMMARY:')
        self.stdout.write('-' * 40)
        ws = report['webhook_summary']
        self.stdout.write(f"  Total Events: {ws['total_events']}")
        self.stdout.write(f"  Processed: {ws['processed']}")
        self.stdout.write(f"  Unprocessed: {ws['unprocessed']}")
        self.stdout.write(f"  Duplicates: {ws['duplicates']}\n")

        self.stdout.write('RECONCILIATION SUMMARY:')
        self.stdout.write('-' * 40)
        rs = report['reconciliation_summary']
        self.stdout.write(f"  Total Reconciliations: {rs['total_reconciliations']}")
        self.stdout.write(f"  Matched: {rs['matched']}")
        self.stdout.write(f"  Corrected: {rs['corrected']}")
        self.stdout.write(f"  Failed: {rs['failed']}\n")

        self.stdout.write('HEALTH METRICS:')
        self.stdout.write('-' * 40)
        hm = report['health_metrics']
        self.stdout.write(f"  Success Rate: {hm['success_rate_percent']}%")
        self.stdout.write(f"  Unprocessed Webhooks: {hm['unprocessed_webhooks']}")
        self.stdout.write(f"  Duplicate Webhooks: {hm['duplicate_webhooks_detected']}")
        self.stdout.write(f"  Overdue Pending: {hm['overdue_pending_payments']}")
        
        status = hm['health_status']
        status_display = f'● {status}'
        if status == 'HEALTHY':
            self.stdout.write(self.style.SUCCESS(f"  Status: {status_display}"))
        elif status == 'WARNING':
            self.stdout.write(self.style.WARNING(f"  Status: {status_display}"))
        else:
            self.stdout.write(self.style.ERROR(f"  Status: {status_display}"))

        self.stdout.write('\n' + '=' * 60 + '\n')
