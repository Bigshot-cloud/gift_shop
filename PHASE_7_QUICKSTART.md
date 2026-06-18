# Phase 7: Operational Automation - Quick Start Guide

## Overview
This guide provides setup and validation instructions for Phase 7 automated operational infrastructure (Celery Beat scheduling, API tests, webhook reliability).

## 1. Prerequisites

### Installed Dependencies ✅
All required packages are in `requirements.txt`:
- `celery==5.5.0` - Task queue
- `django-celery-beat==2.5.0` - Beat scheduler
- `pytest==7.4.3` - Test framework
- `pytest-django==4.7.0` - Django testing
- `factory-boy==3.3.0` - Test fixtures
- `faker==22.0.0` - Fake data generation
- `djangorestframework==3.15.0` - API framework

### Redis Service ⚠️
Beat requires Redis running:
```bash
# Windows: Start Redis service or use Windows Subsystem for Linux
redis-server

# Linux/Mac:
redis-server

# Or via Docker:
docker run -d -p 6379:6379 redis:latest
```

### Database ✅
Django ORM already configured for SQLite (development) and PostgreSQL (production)

## 2. System Validation

### Step 1: Run Django Checks
```bash
python manage.py check
```
**Expected output**: `System check identified no issues (0 silenced)`

### Step 2: Run Migrations
```bash
python manage.py migrate
```
**Expected output**: No errors, all migrations applied

### Step 3: Verify Celery Task Loading
```bash
celery -A config inspect registered
```
**Expected output**: List of 8+ registered tasks including:
- `payments.tasks.reconcile_payments_task`
- `payments.tasks.verify_payment_status_task`
- `cart.tasks.cleanup_abandoned_carts_task`
- `shop.tasks.send_low_stock_alerts_task`
- `orders.tasks.generate_daily_sales_summary_task`
- `core.tasks.retry_failed_emails_task`
- `core.tasks.send_welcome_email_task`
- `core.tasks.send_order_confirmation_email_task`

## 3. API Test Suite

### Run Full Test Suite
```bash
pytest tests/api/ -v
```

### Run Specific Test Module
```bash
# Cart tests
pytest tests/api/test_cart.py -v

# Checkout tests
pytest tests/api/test_checkout.py -v

# Payment tests
pytest tests/api/test_payments.py -v

# Order tests
pytest tests/api/test_orders.py -v

# Webhook tests (requires PAYSTACK_SECRET_KEY in env)
pytest tests/api/test_webhooks.py -v
```

### Generate Coverage Report
```bash
pytest tests/api/ --cov=api --cov=payments --cov=cart --cov=orders --cov-report=html
open htmlcov/index.html
```

## 4. Webhook Testing

### Manual Webhook Signature Test
```python
import hmac
import hashlib
import json

# Paystack webhook test
secret = "your_paystack_secret_key"
payload = {
    "event": "charge.success",
    "data": {
        "reference": "test_ref_12345",
        "id": "123456",
        "status": "success"
    }
}

body = json.dumps(payload).encode('utf-8')
signature = hmac.new(
    secret.encode('utf-8'), 
    body, 
    hashlib.sha512
).hexdigest()

print(f"Signature: {signature}")
```

### Test Webhook Endpoint with cURL
```bash
# Get test signature (replace with actual secret key)
curl -X POST http://localhost:8000/payments/callback/paystack/ \
  -H "Content-Type: application/json" \
  -H "X-Paystack-Signature: <signature>" \
  -d '{
    "event": "charge.success",
    "data": {
      "reference": "test_ref_12345",
      "id": "123456",
      "status": "success"
    }
  }'
```

## 5. Beat Scheduler Testing

### Start Celery Beat Daemon
```bash
celery -A config beat -l info
```

**Expected output**:
```
celery beat v5.5.0 (opalescent)
...
[tasks]
  . payments.tasks.reconcile_payments_task
  . payments.tasks.verify_payment_status_task
  . cart.tasks.cleanup_abandoned_carts_task
  ...
```

### Monitor Scheduled Tasks
```bash
# Terminal 1: Start Celery Worker
celery -A config worker -l info

# Terminal 2: Start Celery Beat
celery -A config beat -l info

# Terminal 3: Monitor task execution
celery -A config inspect active
celery -A config inspect scheduled
```

### Verify Beat Schedule Configuration
```bash
celery -A config inspect scheduled
```

**Expected output**: All 8 tasks with their next execution times

## 6. Operational Reports

### Generate Reconciliation Summary
```bash
# Text format
python manage.py reconciliation_summary --days 1 --format text

# JSON format (for monitoring systems)
python manage.py reconciliation_summary --days 7 --format json
```

### View Payment Health in Admin
```bash
python manage.py runserver

# Navigate to http://localhost:8000/admin/payments/payment/
```

**Admin features**:
- Payment list with status indicators (green/orange/red)
- Verification age display
- Bulk retry action
- Daily revenue metrics
- Webhook event monitoring

## 7. Common Issues & Troubleshooting

### Issue: "No module named 'celery.schedules'"
**Solution**: 
```bash
pip install celery==5.5.0
```

### Issue: "Redis connection refused"
**Solution**: Start Redis:
```bash
redis-server
```

### Issue: "ModuleNotFoundError: No module named 'tests'"
**Solution**: Add to root directory:
```bash
# If missing, create: tests/__init__.py
touch tests/__init__.py
```

### Issue: "Database table does not exist"
**Solution**:
```bash
python manage.py makemigrations
python manage.py migrate
```

### Issue: Webhook signature verification failing
**Checklist**:
- [ ] `PAYSTACK_SECRET_KEY` environment variable set correctly
- [ ] Raw request body used for signature (not parsed JSON)
- [ ] HMAC-SHA512 algorithm used for Paystack
- [ ] HMAC-SHA256 used for Flutterwave
- [ ] Signature case-insensitive comparison using `hmac.compare_digest()`

## 8. Production Deployment Checklist

### Before Deploying
- [ ] All tests passing: `pytest tests/ -q`
- [ ] No Django check warnings: `python manage.py check --deploy`
- [ ] Celery worker and beat processes can start
- [ ] Redis/cache backend operational
- [ ] Payment provider credentials configured
- [ ] Email settings configured
- [ ] Logging configured with Sentry
- [ ] Database backups configured

### After Deploying
- [ ] Celery Beat daemon running continuously
- [ ] Celery Worker processing tasks
- [ ] Reconciliation reports generating daily
- [ ] Payment webhook handlers active
- [ ] Admin dashboard accessible

## 9. Monitoring & Alerts

### Key Metrics to Monitor
```bash
# Every 5 minutes
python manage.py reconciliation_summary --days 1 --format json | grep health_status

# Daily
python manage.py reconciliation_summary --days 1 --format text

# Weekly
python manage.py reconciliation_summary --days 7 --format json
```

### Alert Thresholds
- **CRITICAL**: Success rate < 90%, unprocessed webhooks > 10, overdue pending > 5
- **WARNING**: Success rate < 95%, unprocessed webhooks > 5, overdue pending > 2
- **HEALTHY**: All within normal ranges

## 10. File Structure Reference

```
MrsPriddy/
├── config/
│   ├── celery.py              # Beat schedule configuration
│   ├── settings.py            # Django settings
│   └── urls.py                # API schema endpoint
├── payments/
│   ├── models.py              # Payment, WebhookEvent, PaymentReconciliationLog
│   ├── services.py            # Webhook verification & reconciliation logic
│   ├── tasks.py               # 4 payment-related tasks
│   ├── admin_operations.py    # Admin interface enhancements
│   └── views.py               # Webhook callback handlers
├── cart/
│   └── tasks.py               # 1 cleanup task
├── shop/
│   └── tasks.py               # 1 low stock alert task
├── orders/
│   └── tasks.py               # 1 sales summary task
├── core/
│   ├── tasks.py               # Updated with retry_failed_emails_task
│   ├── email_services.py      # Email sending logic
│   └── models.py              # SiteSetting model
├── api/
│   ├── views.py               # Checkout & payment endpoints
│   ├── serializers.py         # DRF serializers
│   └── urls.py                # API routing
├── tests/
│   ├── conftest.py            # Pytest fixtures & factories
│   └── api/
│       ├── test_cart.py       # 7 cart tests
│       ├── test_checkout.py   # 5 checkout tests
│       ├── test_payments.py   # 6 payment tests
│       ├── test_orders.py     # 4 order tests
│       └── test_webhooks.py   # 10 webhook tests
├── management/
│   └── management/commands/
│       ├── reconciliation_summary.py  # Report generator
│       └── sales_report.py            # Daily summary
├── pytest.ini                 # Test configuration
├── requirements.txt           # All dependencies
└── PHASE_7_PROGRESS.md        # This documentation
```

## 11. Next Steps

1. **Validate**: Run Django checks and pytest suite
2. **Test**: Execute webhook tests with Postman
3. **Monitor**: Set up cron job for daily reconciliation reports
4. **Deploy**: Follow production deployment checklist

---

**Phase 7 Operational Automation is ready for validation and deployment.**
