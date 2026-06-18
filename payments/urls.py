from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('initiate/<int:order_id>/', views.initiate_payment, name='initiate'),
    path('callback/paystack/', views.paystack_callback, name='paystack_callback'),
    path('callback/flutterwave/', views.flutterwave_callback, name='flutterwave_callback'),
    path('callback/mobile-money/', views.mobile_money_callback, name='mobile_money_callback'),
    path('success/', views.payment_success, name='success'),
    path('cancelled/', views.payment_cancelled, name='cancelled'),
]