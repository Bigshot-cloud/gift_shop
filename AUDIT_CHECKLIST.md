# Mrs Priddy Production Audit Checklist

## ✅ Logging & Monitoring
- [ ] Structured JSON logs for Django, requests, and payments
- [ ] Sentry integration configured with `SENTRY_DSN`
- [ ] Uptime monitoring flag enabled via `UPTIME_MONITORING_ENABLED`
- [ ] Payment logs captured in `PaymentLog` and provider callbacks persisted

## ✅ API & Platform Readiness
- [ ] Django REST Framework installed and registered
- [ ] Public API endpoints for products, cart, payments, and dashboard
- [ ] CORS configured for headless storefronts and integration clients
- [ ] API routes exposed under `/api/`

## ✅ Business Settings & Admin
- [ ] Dynamic site settings for shipping, tax, banners, and social links
- [ ] Admin fieldsets organized for promotions, shipping, and contact
- [ ] Default site settings created automatically if none exist

## ✅ Deployment Configuration
- [ ] Gunicorn configuration available in `gunicorn.conf.py`
- [ ] Deployment shell helper in `scripts/deploy.sh`
- [ ] Production settings cover security, caching, and email
- [ ] `.env.example` includes monitoring, Sentry, and CORS variables

## ✅ Verification Tasks
- [ ] Run Django migrations for `core` and `payments`
- [ ] Confirm `api` app registers and serves API routes
- [ ] Validate request logging and suspicious request warnings
- [ ] Test payment log objects are created on payment lifecycle events
