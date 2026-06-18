from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('history/', views.OrderHistoryView.as_view(), name='history'),
    path('detail/<int:pk>/', views.OrderDetailView.as_view(), name='detail'),
    path('detail/<int:pk>/cancel/', views.CancelOrderView.as_view(), name='cancel'),
    path('detail/<int:pk>/feedback/', views.OrderFeedbackView.as_view(), name='feedback'),
]
