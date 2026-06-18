from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction, IntegrityError
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse
from django.views.generic import DetailView, ListView, TemplateView, View
from django.core.exceptions import ValidationError
import logging

from cart.services import get_or_create_cart
from shop.models import InventoryLog
from .forms import DeliveryAddressForm, OrderFeedbackForm
from .models import DeliveryAddress, Order, OrderItem
from core.tasks import send_order_confirmation_email_task

logger = logging.getLogger(__name__)


class CheckoutView(View):
    template_name = 'checkout.html'

    def get(self, request):
        cart = get_or_create_cart(request)
        if not cart.items.exists():
            messages.warning(request, 'Your cart is empty.')
            return redirect('cart:cart')

        form = DeliveryAddressForm()
        return self.render_to_response(request, {'cart': cart, 'form': form})

    def post(self, request):
        cart = get_or_create_cart(request)
        if not cart.items.exists():
            messages.warning(request, 'Your cart is empty.')
            return redirect('cart:cart')

        form = DeliveryAddressForm(request.POST)
        if form.is_valid():
            return self.process_order(request, cart, form)
        return self.render_to_response(request, {'cart': cart, 'form': form})

    def process_order(self, request, cart, form):
        try:
            order_type = form.cleaned_data.get('order_type', 'standard')
            with transaction.atomic():
                # Validate stock availability for standard orders
                for item in cart.items.select_related('product').all():
                    if item.product is None or not item.product.is_active:
                        logger.warning(f"Inactive or missing product in cart: {item.product} for user {request.user}")
                        messages.error(request, f'Sorry, {item.product.name} is not available.')
                        return redirect('cart:cart')

                    if order_type == 'standard':
                        if not item.product.is_in_stock:
                            logger.warning(f"Out of stock product in cart: {item.product.name} for user {request.user}")
                            messages.error(request, f'Sorry, {item.product.name} is currently out of stock.')
                            return redirect('cart:cart')

                        if item.quantity > item.product.stock:
                            logger.warning(f"Insufficient stock for {item.product.name}: requested {item.quantity}, available {item.product.stock}")
                            messages.error(request, f'Sorry, only {item.product.stock} units of {item.product.name} are available.')
                            return redirect('cart:cart')

                # Create delivery address
                address = form.save(commit=False)
                if request.user.is_authenticated:
                    address.user = request.user
                address.save()

                payment_method = form.cleaned_data.get('payment_method', 'credit_card')

                # Create order
                order = Order.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    delivery_address=address,
                    subtotal=cart.subtotal,
                    discount_amount=cart.discount_amount,
                    coupon=cart.coupon,
                    delivery_fee=5.00,  # Fixed delivery fee for now
                    order_type=order_type,
                    payment_method=payment_method,
                )

                # Create order items and update stock
                for item in cart.items.select_related('product').all():
                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        quantity=item.quantity,
                        price=item.product.current_price,  # Use current price
                    )

                    if order_type == 'standard':
                        item.product.stock -= item.quantity
                        inventory_action = 'sale'
                    elif order_type == 'reservation':
                        reserved = min(item.quantity, item.product.stock)
                        if reserved > 0:
                            item.product.stock -= reserved
                        inventory_action = 'reservation'
                    else:
                        inventory_action = 'reservation'

                    item.product.save()

                    InventoryLog.objects.create(
                        product=item.product,
                        order=order,
                        action=inventory_action,
                        quantity=item.quantity,
                        remaining_stock=item.product.stock,
                        note=f'Order {order.order_number} placed ({order.get_order_type_display()})'
                    )

                # Clear cart
                cart.items.all().delete()
                cart.active = False
                cart.save()

                logger.info(f"Order {order.order_number} created successfully for user {request.user}")

                # Send confirmation email
                from core.email_services import send_order_confirmation_email
                send_order_confirmation_email_task.delay(order.id)

                messages.success(request, f'Order {order.order_number} placed successfully!')
                if payment_method in ['credit_card', 'mobile_money']:
                    return redirect('payments:initiate', order_id=order.pk)
                return redirect('orders:detail', pk=order.pk)

        except IntegrityError as e:
            logger.error(f"Database integrity error during order creation: {e}")
            messages.error(request, 'A database error occurred. Please try again.')
            return redirect('cart:cart')
        except ValidationError as e:
            logger.error(f"Validation error during order creation: {e}")
            messages.error(request, str(e))
            return redirect('cart:cart')
        except Exception as e:
            logger.error(f"Unexpected error during order creation: {e}", exc_info=True)
            messages.error(request, 'An unexpected error occurred. Please try again.')
            return redirect('cart:cart')

    def render_to_response(self, request, context):
        from django.shortcuts import render
        return render(request, self.template_name, context)


class OrderHistoryView(LoginRequiredMixin, ListView):
    template_name = 'order_history.html'
    model = Order
    context_object_name = 'orders'
    paginate_by = 10

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


class OrderDetailView(LoginRequiredMixin, DetailView):
    template_name = 'order_detail.html'
    model = Order

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = self.object
        
        context['feedback_form'] = OrderFeedbackForm()
        context['can_cancel'] = order.can_be_cancelled
        context['can_submit_feedback'] = order.can_accept_feedback and not order.feedbacks.exists()
        context['can_pay'] = (
            order.payment_status == 'pending'
            and order.payment_method != 'pay_on_delivery'
            and order.status == 'pending'
        )

        # Analytics data for purchase tracking
        context['analytics_purchase'] = {
            'id': order.order_number,
            'value': float(order.total),
            'currency': 'GBP',
            'items': [{
                'item_id': item.product.id,
                'item_name': item.product.name,
                'category': item.product.category.name,
                'price': float(item.price),
                'quantity': item.quantity
            } for item in order.items.all()],
            'content_ids': [item.product.id for item in order.items.all()]
        }
        
        return context


class CancelOrderView(LoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk, user=request.user)
        if not order.can_be_cancelled:
            messages.warning(request, 'This order cannot be cancelled at this stage.')
            return redirect(order.get_absolute_url())

        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Order {order.order_number} has been cancelled.')
        return redirect(order.get_absolute_url())


class OrderFeedbackView(LoginRequiredMixin, View):
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk, user=request.user)
        if not order.can_accept_feedback:
            messages.error(request, 'Feedback can only be submitted for completed orders.')
            return redirect(order.get_absolute_url())

        if order.feedbacks.exists():
            messages.warning(request, 'You have already submitted feedback for this order.')
            return redirect(order.get_absolute_url())

        form = OrderFeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.order = order
            feedback.user = request.user
            feedback.save()
            messages.success(request, 'Thank you for your feedback.')
            return redirect(order.get_absolute_url())

        messages.error(request, 'Please correct the feedback form and try again.')
        return redirect(order.get_absolute_url())
