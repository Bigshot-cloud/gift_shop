from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token
from .routers import router
from .views import DashboardAPIView, CheckoutAPIView, PaymentInitiateAPIView, PaymentVerifyAPIView

urlpatterns = [
    path('checkout/', CheckoutAPIView.as_view(), name='api-checkout'),
    path('payments/initiate/', PaymentInitiateAPIView.as_view(), name='api-payment-initiate'),
    path('payments/verify/', PaymentVerifyAPIView.as_view(), name='api-payment-verify'),
    path('auth/token/', obtain_auth_token, name='api-token-auth'),
    path('dashboard/', DashboardAPIView.as_view(), name='api-dashboard'),
    path('', include(router.urls)),
]
