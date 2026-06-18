import json
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from .services import get_payment_service


@login_required
def initiate_payment(request, order_id):
    """Initiate payment for an order"""
    from orders.models import Order

    provider_map = {
        'credit_card': 'paystack',
        'mobile_money': 'mobile_money',
    }

    try:
        order = Order.objects.get(id=order_id, user=request.user)
        if order.status != 'pending' or order.payment_status != 'pending':
            messages.error(request, 'Order is not ready for payment')
            return redirect('orders:detail', pk=order_id)

        if order.payment_method == 'pay_on_delivery':
            messages.info(request, 'Your order has been placed and will be paid on delivery.')
            return redirect('orders:detail', pk=order_id)

        provider = provider_map.get(order.payment_method)
        if not provider:
            messages.error(request, 'Selected payment method cannot be processed online.')
            return redirect('orders:detail', pk=order_id)

        if hasattr(order, 'payment'):
            payment = order.payment
            result = {'payment': payment}
        else:
            service = get_payment_service(provider)
            result = service.initiate_payment(
                order=order,
                user=request.user,
                amount=order.total,
                currency='GBP'
            )
            payment = result['payment']

        if payment.status == 'pending':
            if payment.payment_method in ['paystack', 'flutterwave']:
                payment_data = payment.payment_data or {}
                authorization_url = result.get('authorization_url') or payment_data.get('data', {}).get('authorization_url')
                if authorization_url:
                    return redirect(authorization_url)

                messages.warning(request, 'Payment session is pending. Please try again or contact support if you cannot continue.')
                return redirect('orders:detail', pk=order_id)

            return render(request, 'payments/mobile_money.html', {
                'payment': payment,
                'order': order
            })

        messages.error(request, 'Payment already processed')
        return redirect('orders:detail', pk=order_id)

    except Order.DoesNotExist:
        messages.error(request, 'Order not found')
        return redirect('orders:history')
    except Exception as e:
        messages.error(request, f'Payment initiation failed: {str(e)}')
        return redirect('orders:detail', pk=order_id)


def _handle_webhook_response(payment):
    if payment and payment.is_successful:
        order = payment.order
        order.payment_status = 'paid'
        if order.status == 'pending':
            order.status = 'processing'
        order.save(update_fields=['status', 'payment_status'])

        try:
            from core.email_services import send_shipping_update_email
            send_shipping_update_email(order)
        except Exception:
            pass


@csrf_exempt
@require_POST
def paystack_callback(request):
    """Handle Paystack payment callback"""
    try:
        callback_data = json.loads(request.body)
        headers = dict(request.headers)
        service = get_payment_service('paystack')
        payment = service.process_callback(callback_data, headers=headers, raw_body=request.body)
        _handle_webhook_response(payment)
        return JsonResponse({'status': 'success'})
    except Exception as exc:
        return JsonResponse({'status': 'error', 'message': str(exc)}, status=400)


@csrf_exempt
@require_POST
def flutterwave_callback(request):
    """Handle Flutterwave payment callback"""
    try:
        callback_data = json.loads(request.body)
        headers = dict(request.headers)
        service = get_payment_service('flutterwave')
        payment = service.process_callback(callback_data, headers=headers, raw_body=request.body)
        _handle_webhook_response(payment)
        return JsonResponse({'status': 'success'})
    except Exception as exc:
        return JsonResponse({'status': 'error', 'message': str(exc)}, status=400)


@csrf_exempt
@require_POST
def mobile_money_callback(request):
    """Handle Mobile Money payment callback"""
    try:
        callback_data = json.loads(request.body)
        headers = dict(request.headers)
        service = get_payment_service('mobile_money')
        payment = service.process_callback(callback_data, headers=headers, raw_body=request.body)
        _handle_webhook_response(payment)
        return JsonResponse({'status': 'success'})
    except Exception as exc:
        return JsonResponse({'status': 'error', 'message': str(exc)}, status=400)


@login_required
def payment_success(request):
    """Handle successful payment return"""
    reference = request.GET.get('reference')
    if reference:
        try:
            from .models import Payment
            payment = Payment.objects.get(reference=reference, user=request.user)
            if payment.is_successful:
                messages.success(request, 'Payment completed successfully!')
            else:
                messages.warning(request, 'Payment is being processed. Please check your order status.')
        except Payment.DoesNotExist:
            messages.error(request, 'Payment not found')

    return redirect('orders:history')


@login_required
def payment_cancelled(request):
    """Handle cancelled payment return"""
    reference = request.GET.get('reference')
    if reference:
        try:
            from .models import Payment
            payment = Payment.objects.get(reference=reference, user=request.user)
            payment.status = 'cancelled'
            payment.save()
            messages.warning(request, 'Payment was cancelled.')
        except Payment.DoesNotExist:
            pass

    return redirect('orders:history')
