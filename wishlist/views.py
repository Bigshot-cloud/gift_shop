from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from .models import Wishlist
from shop.models import Product


@method_decorator(login_required, name='dispatch')
class WishlistView(View):
    template_name = 'wishlist.html'

    def get(self, request):
        wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
        return render(request, self.template_name, {'wishlist': wishlist})


@method_decorator(login_required, name='dispatch')
class ToggleWishlistView(View):
    def post(self, request):
        product = get_object_or_404(Product, pk=request.POST.get('product_id'))
        wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
        if wishlist.products.filter(pk=product.pk).exists():
            wishlist.products.remove(product)
        else:
            wishlist.products.add(product)
        return redirect(request.META.get('HTTP_REFERER', '/'))
