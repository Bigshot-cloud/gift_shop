from django.urls import path
from .views import BuilderView

app_name = 'builder'

urlpatterns = [
    path('', BuilderView.as_view(), name='builder'),
    path('add-item/', BuilderView.as_view(), name='add_item'),
    path('remove-item/', BuilderView.as_view(), name='remove_item'),
    path('checkout/', BuilderView.as_view(), name='checkout'),
]
