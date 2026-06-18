from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    path('faq/', views.FAQView.as_view(), name='faq'),
    path('track-order/', views.TrackOrderView.as_view(), name='track_order'),
    path('health/', views.HealthCheckView.as_view(), name='health_check'),
    path('legal/<str:page_type>/', views.LegalPageView.as_view(), name='legal_page'),
    path('newsletter/subscribe/', views.NewsletterSubscribeView.as_view(), name='newsletter_subscribe'),
    path('coupon/apply/', views.ApplyCouponView.as_view(), name='apply_coupon'),
]
