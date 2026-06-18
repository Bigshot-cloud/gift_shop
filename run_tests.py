#!/usr/bin/env python
"""
Phase 7 Test Suite Runner
Comprehensive testing of operational automation infrastructure
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


class TestRunner:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.test_dir = self.project_root / 'tests'
        
    def run_django_checks(self):
        """Run Django system checks"""
        print("\n" + "="*60)
        print("1. Django System Checks")
        print("="*60)
        result = subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.returncode != 0:
            print("FAILED:", result.stderr)
            return False
        return True
    
    def run_migrations(self):
        """Ensure database is up to date"""
        print("\n" + "="*60)
        print("2. Database Migrations")
        print("="*60)
        result = subprocess.run(
            [sys.executable, 'manage.py', 'migrate'],
            cwd=self.project_root,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.returncode != 0:
            print("FAILED:", result.stderr)
            return False
        return True
    
    def run_api_tests(self, specific_test=None):
        """Run API test suite"""
        print("\n" + "="*60)
        print("3. API Test Suite")
        print("="*60)
        
        test_path = specific_test or 'tests/api/'
        cmd = [sys.executable, '-m', 'pytest', test_path, '-v', '--tb=short']
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=False,
            text=True
        )
        return result.returncode == 0
    
    def run_webhook_tests(self):
        """Run webhook reliability tests"""
        print("\n" + "="*60)
        print("4. Webhook Reliability Tests")
        print("="*60)
        
        cmd = [sys.executable, '-m', 'pytest', 'tests/api/test_webhooks.py', '-v']
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=False,
            text=True
        )
        return result.returncode == 0
    
    def run_coverage(self):
        """Run tests with coverage"""
        print("\n" + "="*60)
        print("5. Test Coverage Report")
        print("="*60)
        
        cmd = [
            sys.executable, '-m', 'pytest',
            'tests/api/',
            '--cov=api',
            '--cov=payments',
            '--cov=cart',
            '--cov=orders',
            '--cov-report=term-missing',
            '-v'
        ]
        
        result = subprocess.run(
            cmd,
            cwd=self.project_root,
            capture_output=False,
            text=True
        )
        return result.returncode == 0
    
    def verify_celery_tasks(self):
        """Verify Celery tasks are registered"""
        print("\n" + "="*60)
        print("6. Celery Task Verification")
        print("="*60)
        
        try:
            os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
            import django
            django.setup()
            
            from config.celery import app as celery_app
            import payments.tasks  # noqa: F401
            import cart.tasks  # noqa: F401
            import shop.tasks  # noqa: F401
            import orders.tasks  # noqa: F401
            import core.tasks  # noqa: F401

            registered_tasks = celery_app.tasks.keys()
            print(f"Total registered tasks: {len(registered_tasks)}\n")
            
            required_tasks = [
                'payments.tasks.reconcile_payments_task',
                'payments.tasks.verify_payment_status_task',
                'cart.tasks.cleanup_abandoned_carts_task',
                'shop.tasks.send_low_stock_alerts_task',
                'orders.tasks.generate_daily_sales_summary_task',
                'core.tasks.retry_failed_emails_task',
            ]
            
            all_present = True
            for task in required_tasks:
                present = task in registered_tasks
                status = "✓" if present else "✗"
                print(f"  {status} {task}")
                if not present:
                    all_present = False
            
            return all_present
        except Exception as e:
            print(f"Error verifying tasks: {e}")
            return False
    
    def generate_reconciliation_report(self):
        """Generate reconciliation report"""
        print("\n" + "="*60)
        print("7. Reconciliation Report Generation")
        print("="*60)
        
        result = subprocess.run(
            [sys.executable, 'manage.py', 'reconciliation_summary', '--days', '1', '--format', 'text'],
            cwd=self.project_root,
            capture_output=False,
            text=True
        )
        return result.returncode == 0
    
    def run_all(self):
        """Run all validation tests"""
        print("\n" + "█"*60)
        print("  PHASE 7 OPERATIONAL AUTOMATION - VALIDATION SUITE")
        print("█"*60)
        
        checks = [
            ("Django Checks", self.run_django_checks),
            ("Database Migrations", self.run_migrations),
            ("Celery Task Verification", self.verify_celery_tasks),
            ("API Tests", self.run_api_tests),
            ("Webhook Tests", self.run_webhook_tests),
            ("Coverage Report", self.run_coverage),
            ("Reconciliation Report", self.generate_reconciliation_report),
        ]
        
        results = {}
        for name, check_func in checks:
            try:
                results[name] = check_func()
            except Exception as e:
                print(f"ERROR in {name}: {e}")
                results[name] = False
        
        # Summary
        print("\n" + "="*60)
        print("VALIDATION SUMMARY")
        print("="*60)
        for name, passed in results.items():
            status = "✓ PASS" if passed else "✗ FAIL"
            print(f"  {status}: {name}")
        
        total_passed = sum(1 for v in results.values() if v)
        total_checks = len(results)
        print(f"\nTotal: {total_passed}/{total_checks} checks passed")
        
        if total_passed == total_checks:
            print("\n🎉 ALL VALIDATION CHECKS PASSED! Phase 7 is ready for deployment.")
            return 0
        else:
            print("\n⚠️  Some checks failed. Review output above for details.")
            return 1


def main():
    parser = argparse.ArgumentParser(
        description='Phase 7 Test Suite Runner'
    )
    parser.add_argument(
        '--api-only',
        action='store_true',
        help='Run only API tests'
    )
    parser.add_argument(
        '--webhook-only',
        action='store_true',
        help='Run only webhook tests'
    )
    parser.add_argument(
        '--coverage',
        action='store_true',
        help='Generate coverage report'
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help='Run quick validation (checks + migrations only)'
    )
    
    args = parser.parse_args()
    runner = TestRunner()
    
    if args.quick:
        result = (
            runner.run_django_checks() and
            runner.run_migrations()
        )
        return 0 if result else 1
    
    if args.api_only:
        return 0 if runner.run_api_tests() else 1
    
    if args.webhook_only:
        return 0 if runner.run_webhook_tests() else 1
    
    if args.coverage:
        return 0 if runner.run_coverage() else 1
    
    return runner.run_all()


if __name__ == '__main__':
    sys.exit(main())
