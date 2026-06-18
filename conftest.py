import pytest
from django.contrib.auth.models import User
from django.test import Client, RequestFactory
from decimal import Decimal
import factory
from factory.django import DjangoModelFactory

from shop.models import Category, Product, ProductImage, ProductReview
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem, DeliveryAddress
from builder.models import HamperBuilder
from wishlist.models import Wishlist


# ==================== FACTORIES ====================

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.Faker('email')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')


class CategoryFactory(DjangoModelFactory):
    class Meta:
        model = Category

    name = factory.Faker('word')
    slug = factory.Faker('slug')
    description = factory.Faker('text')


class ProductFactory(DjangoModelFactory):
    class Meta:
        model = Product

    category = factory.SubFactory(CategoryFactory)
    name = factory.Faker('word')
    slug = factory.Faker('slug')
    description = factory.Faker('text')
    short_description = factory.Faker('sentence')
    price = factory.Faker('pydecimal', left_digits=4, right_digits=2, positive=True, min_value=Decimal('1'))
    sale_price = None
    stock = factory.Faker('pyint', min_value=0, max_value=100)
    featured = False
    is_active = True


class ProductImageFactory(DjangoModelFactory):
    class Meta:
        model = ProductImage

    product = factory.SubFactory(ProductFactory)
    alt_text = factory.Faker('sentence')


class ProductReviewFactory(DjangoModelFactory):
    class Meta:
        model = ProductReview

    user = factory.SubFactory(UserFactory)
    product = factory.SubFactory(ProductFactory)
    rating = factory.Faker('pyint', min_value=1, max_value=5)
    comment = factory.Faker('text')


class CartFactory(DjangoModelFactory):
    class Meta:
        model = Cart

    user = None
    session_key = factory.Faker('sha256')
    active = True


class CartItemFactory(DjangoModelFactory):
    class Meta:
        model = CartItem

    cart = factory.SubFactory(CartFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = 1


class DeliveryAddressFactory(DjangoModelFactory):
    class Meta:
        model = DeliveryAddress

    user = factory.SubFactory(UserFactory)
    full_name = factory.Faker('name')
    phone = factory.Faker('phone_number')
    address = factory.Faker('address')
    city = factory.Faker('city')
    region = factory.Faker('state')
    notes = factory.Faker('text')


class OrderFactory(DjangoModelFactory):
    class Meta:
        model = Order

    user = factory.SubFactory(UserFactory)
    status = 'pending'
    payment_status = 'pending'
    delivery_address = factory.SubFactory(DeliveryAddressFactory)
    subtotal = factory.Faker('pydecimal', left_digits=5, right_digits=2, positive=True, min_value=Decimal('10'))
    delivery_fee = Decimal('5.00')
    total = factory.LazyAttribute(lambda o: o.subtotal + o.delivery_fee)


class OrderItemFactory(DjangoModelFactory):
    class Meta:
        model = OrderItem

    order = factory.SubFactory(OrderFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = 1
    price = factory.Faker('pydecimal', left_digits=4, right_digits=2, positive=True, min_value=Decimal('1'))


class HamperBuilderFactory(DjangoModelFactory):
    class Meta:
        model = HamperBuilder

    user = factory.SubFactory(UserFactory)
    basket_type = 'wicker'
    ribbon = 'gold'
    custom_message = ''
    total_price = Decimal('0.00')

    @factory.post_generation
    def selected_items(obj, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for item in extracted:
                obj.selected_items.add(item)


class WishlistFactory(DjangoModelFactory):
    class Meta:
        model = Wishlist

    user = factory.SubFactory(UserFactory)

    @factory.post_generation
    def products(obj, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for product in extracted:
                obj.products.add(product)


# ==================== FIXTURES ====================

@pytest.fixture
def client():
    """Provide a Django test client."""
    return Client()


@pytest.fixture
def request_factory():
    """Provide a request factory."""
    return RequestFactory()


@pytest.fixture
def user():
    """Provide an authenticated user."""
    return UserFactory()


@pytest.fixture
def admin_user():
    """Provide a superuser."""
    user = UserFactory(is_staff=True, is_superuser=True)
    return user


@pytest.fixture
def authenticated_client(client, user):
    """Provide a client with authenticated user."""
    client.force_login(user)
    return client


@pytest.fixture
def category():
    """Provide a product category."""
    return CategoryFactory()


@pytest.fixture
def product(category):
    """Provide a product."""
    return ProductFactory(category=category, stock=10)


@pytest.fixture
def products(category):
    """Provide multiple products."""
    return ProductFactory.create_batch(5, category=category)


@pytest.fixture
def cart():
    """Provide a cart for anonymous user."""
    return CartFactory()


@pytest.fixture
def cart_with_items(cart, product):
    """Provide a cart with items."""
    CartItemFactory(cart=cart, product=product, quantity=2)
    return cart


@pytest.fixture
def user_cart(user):
    """Provide a cart for authenticated user."""
    cart, _ = Cart.objects.get_or_create(user=user, active=True)
    return cart


@pytest.fixture
def delivery_address(user):
    """Provide a delivery address."""
    return DeliveryAddressFactory(user=user)


@pytest.fixture
def order(user, delivery_address):
    """Provide an order."""
    return OrderFactory(user=user, delivery_address=delivery_address)


@pytest.fixture
def order_with_items(order, product):
    """Provide an order with items."""
    OrderItemFactory(order=order, product=product, quantity=2, price=product.price)
    return order


@pytest.fixture
def hamper_builder(user):
    """Provide a hamper builder."""
    return HamperBuilderFactory(user=user)


@pytest.fixture
def hamper_builder_with_items(hamper_builder, products):
    """Provide a hamper builder with items."""
    for product in products[:3]:
        hamper_builder.selected_items.add(product)
    return hamper_builder


@pytest.fixture
def wishlist(user, products):
    """Provide a wishlist with items."""
    wishlist = WishlistFactory(user=user)
    for product in products[:3]:
        wishlist.products.add(product)
    return wishlist
