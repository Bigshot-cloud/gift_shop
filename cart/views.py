from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View
from .services import add_product, get_or_create_cart, remove_item, update_item
from shop.models import Product


class CartView(View):
    template_name = 'cart.html'

    def get(self, request):
        cart = get_or_create_cart(request)
        return render(request, self.template_name, {'cart': cart})


class AddToCartView(View):
    def post(self, request):
        cart = get_or_create_cart(request)
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))
        add_product(cart, product_id, quantity)
        
        # Analytics tracking
        try:
            product = Product.objects.get(id=product_id)
            analytics_data = {
                'id': product.id,
                'name': product.name,
                'price': float(product.price),
                'category': product.category.name,
                'quantity': quantity
            }
            # Store in session for template access
            request.session['analytics_add_to_cart'] = analytics_data
        except Product.DoesNotExist:
            pass
            
        return redirect(request.META.get('HTTP_REFERER', reverse('cart:cart')))


class UpdateCartItemView(View):
    def post(self, request):
        cart = get_or_create_cart(request)
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))
        update_item(cart, product_id, quantity)
        return redirect(reverse('cart:cart'))


class RemoveCartItemView(View):
    def post(self, request):
        cart = get_or_create_cart(request)
        product_id = request.POST.get('product_id')
        remove_item(cart, product_id)
        return redirect(reverse('cart:cart'))
