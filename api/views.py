from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from cart.services import get_or_create_cart, add_product, update_item, remove_item
from shop.models import Product
from orders.models import Order, OrderItem, DeliveryAddress
from payments.models import Payment
from payments.services import get_payment_service
from .serializers import (
    ProductSerializer,
    CartSerializer,
    CartItemSerializer,
    PaymentSerializer,
    CheckoutSerializer,
    OrderSerializer,
    PaymentInitiateSerializer,
    PaymentVerifySerializer,
)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True).select_related('category')
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]


class CartViewSet(viewsets.ViewSet):
    permission_classes = [permissions.AllowAny]

    def get_cart(self, request):
        return get_or_create_cart(request)

    def list(self, request):
        cart = self.get_cart(request)
        serializer = CartSerializer({'items': cart.items.all(), 'subtotal': cart.subtotal})
        return Response(serializer.data)

    def create(self, request):
        cart = self.get_cart(request)
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            quantity = 1

        try:
            add_product(cart, product_id, quantity)
            serializer = CartSerializer({'items': cart.items.all(), 'subtotal': cart.subtotal})
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except ValidationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='update')
    def update_item(self, request):
        cart = self.get_cart(request)
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity')

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response({'detail': 'Quantity must be an integer.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            update_item(cart, product_id, quantity)
            serializer = CartSerializer({'items': cart.items.all(), 'subtotal': cart.subtotal})
            return Response(serializer.data)
        except ValidationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='remove')
    def remove(self, request):
        cart = self.get_cart(request)
        product_id = request.data.get('product_id')

        try:
            remove_item(cart, product_id)
            serializer = CartSerializer({'items': cart.items.all(), 'subtotal': cart.subtotal})
            return Response(serializer.data)
        except ValidationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class CheckoutAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        cart = get_or_create_cart(request)
        if not cart.items.exists():
            return Response({'detail': 'Cart is empty.'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        delivery_data = serializer.validated_data['delivery_address']
        payment_method = serializer.validated_data['payment_method']

        with transaction.atomic():
            address = DeliveryAddress.objects.create(
                user=request.user if request.user.is_authenticated else None,
                full_name=delivery_data['full_name'],
                phone=delivery_data['phone'],
                address=delivery_data['address'],
                city=delivery_data['city'],
                region=delivery_data['region'],
                notes=delivery_data.get('notes', ''),
            )

            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                delivery_address=address,
                subtotal=cart.subtotal,
                delivery_fee=0,
                status='pending',
                payment_status='pending',
            )

            for item in cart.items.select_related('product'):
                if item.quantity > item.product.stock:
                    raise ValidationError(f'Only {item.product.stock} units of {item.product.name} are available.')
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.current_price,
                )
                item.product.stock -= item.quantity
                item.product.save()

            order.save()
            cart.active = False
            cart.save()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class PaymentInitiateAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = Order.objects.filter(id=serializer.validated_data['order_id']).first()
        if not order:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)

        if order.user and request.user != order.user:
            return Response({'detail': 'Order ownership mismatch.'}, status=status.HTTP_403_FORBIDDEN)

        if order.payment_status != 'pending':
            return Response({'detail': 'Order is not pending payment.'}, status=status.HTTP_400_BAD_REQUEST)

        guest_email = serializer.validated_data.get('guest_email')
        service = get_payment_service(serializer.validated_data['payment_method'])

        if request.user.is_authenticated:
            buyer = request.user
        else:
            if not order.user and guest_email:
                class GuestUser:
                    def __init__(self, email):
                        self.email = email
                        self.first_name = ''
                        self.last_name = ''
                        self.username = email

                buyer = GuestUser(guest_email)
            else:
                return Response({'detail': 'Authentication or guest email is required to initiate payment.'}, status=status.HTTP_400_BAD_REQUEST)

        payment_result = service.initiate_payment(
            order=order,
            user=buyer,
            amount=order.total,
            currency='GBP',
        )

        return Response({
            'reference': payment_result['reference'],
            'authorization_url': payment_result.get('authorization_url'),
            'message': payment_result.get('message', 'Payment initiated successfully.'),
        })


class PaymentVerifyAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PaymentVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        payment = Payment.objects.filter(reference=serializer.validated_data['reference']).first()
        if not payment:
            return Response({'detail': 'Payment not found.'}, status=status.HTTP_404_NOT_FOUND)

        service = get_payment_service(payment.payment_method)
        verified_payment = service.verify_payment(payment.reference)
        if not verified_payment:
            return Response({'detail': 'Unable to verify payment now.'}, status=status.HTTP_400_BAD_REQUEST)

        if verified_payment.status == 'completed':
            order = verified_payment.order
            order.payment_status = 'paid'
            if order.status == 'pending':
                order.status = 'processing'
            order.save(update_fields=['payment_status', 'status'])

        return Response(PaymentSerializer(verified_payment).data)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).order_by('-created_at')


class DashboardAPIView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        data = {
            'product_count': Product.objects.filter(is_active=True).count(),
            'active_cart_count': get_or_create_cart(request).items.count() if request.user.is_authenticated else 0,
            'order_count': Order.objects.count(),
            'payment_count': Payment.objects.count(),
            'recent_orders': list(Order.objects.order_by('-created_at')[:5].values('id', 'order_number', 'status', 'total', 'created_at')),
            'recent_payments': list(Payment.objects.order_by('-created_at')[:5].values('id', 'reference', 'status', 'amount', 'currency', 'created_at')),
        }
        return Response(data)
