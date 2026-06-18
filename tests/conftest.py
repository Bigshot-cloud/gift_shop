import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
import factory
from factory.django import DjangoModelFactory
from faker import Faker
from shop.models import Product, Category
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem, DeliveryAddress
from payments.models import Payment


fake = Faker()


class CategoryFactory(DjangoModelFactory):
    class Meta:
        model = Category

    name = fake.word()
    slug = fake.slug()
    description = fake.text()


class ProductFactory(DjangoModelFactory):
    class Meta:
        model = Product

    category = factory.SubFactory(CategoryFactory)
    name = fake.word()
    slug = fake.slug()
    description = fake.text()
    price = fake.pydecimal(left_digits=5, right_digits=2, positive=True, min_value=10)
    stock = fake.random_int(min=10, max=100)
    is_active = True


class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda obj: f'{obj.username}@example.com')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    password = factory.PostGenerationMethodCall('set_password', 'testpassword')


class DeliveryAddressFactory(DjangoModelFactory):
    class Meta:
        model = DeliveryAddress

    user = None
    full_name = fake.name()
    phone = fake.phone_number()
    address = fake.street_address()
    city = fake.city()
    region = fake.state()
    notes = ''


class CartFactory(DjangoModelFactory):
    class Meta:
        model = Cart

    user = None
    session_key = fake.sha256()
    active = True


class CartItemFactory(DjangoModelFactory):
    class Meta:
        model = CartItem

    cart = factory.SubFactory(CartFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = fake.random_int(min=1, max=10)


class OrderFactory(DjangoModelFactory):
    class Meta:
        model = Order

    user = None
    delivery_address = factory.SubFactory(DeliveryAddressFactory)
    subtotal = fake.pydecimal(left_digits=5, right_digits=2, positive=True, min_value=50)
    delivery_fee = fake.pydecimal(left_digits=2, right_digits=2, positive=True)
    status = 'pending'
    payment_status = 'pending'


class PaymentFactory(DjangoModelFactory):
    class Meta:
        model = Payment

    order = factory.SubFactory(OrderFactory)
    user = factory.SubFactory(UserFactory)
    payment_method = 'paystack'
    amount = fake.pydecimal(left_digits=5, right_digits=2, positive=True, min_value=50)
    currency = 'GBP'
    status = 'pending'
    reference = fake.sha256()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def authenticated_client(db):
    user = UserFactory()
    client = APIClient()
    token = Token.objects.create(user=user)
    client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
    return client, user


@pytest.fixture
def sample_product(db):
    return ProductFactory(stock=50)


@pytest.fixture
def sample_order(db):
    user = UserFactory()
    address = DeliveryAddressFactory(user=user)
    return OrderFactory(user=user, delivery_address=address)


@pytest.fixture
def sample_payment(db, sample_order):
    return PaymentFactory(order=sample_order, user=sample_order.user)
