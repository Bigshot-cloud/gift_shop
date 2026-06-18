from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView, View
from .models import HamperBuilder
from .services import (
    get_or_create_builder, add_item_to_builder, remove_item_from_builder,
    update_builder_basket, update_builder_ribbon, update_builder_message,
    calculate_builder_total, add_builder_to_cart
)
from cart.services import get_or_create_cart
from shop.models import Product


class BuilderView(View):
    template_name = 'builder.html'

    def get(self, request):
        builder = get_or_create_builder(request)
        calculate_builder_total(builder)
        context = {
            'builder': builder,
            'builder_steps': ['Basket', 'Goodies', 'Ribbon', 'Message'],
            'builder_baskets': ['Wicker Classic', 'Velvet Box', 'Rustic Crate'],
            'builder_items': Product.objects.filter(featured=True, is_active=True)[:8],
            'selected_basket': builder.get_basket_type_display(),
            'selected_ribbon': builder.get_ribbon_display(),
            'builder_selected_count': builder.item_count,
            'builder_total': builder.total_price,
        }
        return self.render_to_response(request, context)

    def post(self, request):
        builder = get_or_create_builder(request)
        action = request.POST.get('action')

        if action == 'add_item':
            product_id = request.POST.get('product_id')
            if add_item_to_builder(builder, product_id):
                calculate_builder_total(builder)
                messages.success(request, 'Item added to hamper!')
            else:
                messages.warning(request, 'Item already in hamper or not found.')

        elif action == 'remove_item':
            product_id = request.POST.get('product_id')
            remove_item_from_builder(builder, product_id)
            calculate_builder_total(builder)
            messages.success(request, 'Item removed from hamper.')

        elif action == 'update_basket':
            basket = request.POST.get('basket')
            update_builder_basket(builder, basket.lower().replace(' ', ''))
            calculate_builder_total(builder)
            messages.success(request, 'Basket updated!')

        elif action == 'update_ribbon':
            ribbon = request.POST.get('ribbon')
            update_builder_ribbon(builder, ribbon.lower().replace(' ', ''))
            messages.success(request, 'Ribbon updated!')

        elif action == 'update_message':
            message = request.POST.get('message')
            update_builder_message(builder, message)
            messages.success(request, 'Message updated!')

        elif action == 'add_to_cart':
            cart = get_or_create_cart(request)
            add_builder_to_cart(builder, cart)
            messages.success(request, 'Hamper added to cart!')
            return redirect('cart:cart')

        return redirect('builder:builder')

    def render_to_response(self, request, context):
        from django.shortcuts import render
        return render(request, self.template_name, context)
