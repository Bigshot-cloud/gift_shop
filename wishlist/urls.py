from django.urls import path
from .views import ToggleWishlistView, WishlistView

app_name = 'wishlist'

urlpatterns = [
    path('', WishlistView.as_view(), name='wishlist'),
    path('toggle/', ToggleWishlistView.as_view(), name='toggle'),
]
