from django.urls import path
from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.CartView.as_view(), name='cart'),
    path('add/', views.AddToCartView.as_view(), name='add_to_cart'),
    path('update/', views.UpdateCartItemView.as_view(), name='update_item'),
    path('remove/', views.RemoveCartItemView.as_view(), name='remove_item'),
]
