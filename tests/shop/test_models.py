import pytest
from django.test import TestCase
from decimal import Decimal
from shop.models import Category, Product, ProductReview


@pytest.mark.django_db
class TestCategory:
    """Test Category model."""

    def test_category_creation(self, category):
        """Test creating a category."""
        assert category.name is not None
        assert category.slug is not None

    def test_category_str(self, category):
        """Test category string representation."""
        assert str(category) == category.name

    def test_category_ordering(self):
        """Test categories are ordered by name."""
        from conftest import CategoryFactory
        cat1 = CategoryFactory(name='Zebra')
        cat2 = CategoryFactory(name='Apple')
        
        categories = Category.objects.all()
        assert categories.first().name == 'Apple'

    def test_get_absolute_url(self, category):
        """Test category absolute URL."""
        url = category.get_absolute_url()
        assert f'category={category.slug}' in url


@pytest.mark.django_db
class TestProduct:
    """Test Product model."""

    def test_product_creation(self, product):
        """Test creating a product."""
        assert product.name is not None
        assert product.price > 0
        assert product.is_active is True

    def test_product_str(self, product):
        """Test product string representation."""
        assert str(product) == product.name

    def test_product_current_price_without_sale(self, product):
        """Test current_price returns regular price when no sale."""
        assert product.current_price == product.price

    def test_product_current_price_with_sale(self, product):
        """Test current_price returns sale price when available."""
        product.sale_price = Decimal('5.00')
        product.save()
        assert product.current_price == Decimal('5.00')

    def test_product_is_in_stock(self, product):
        """Test is_in_stock property."""
        product.stock = 5
        assert product.is_in_stock is True
        
        product.stock = 0
        assert product.is_in_stock is False

    def test_product_average_rating_no_reviews(self, product):
        """Test average rating with no reviews."""
        assert product.average_rating == 0

    def test_product_average_rating_with_reviews(self, product):
        """Test average rating calculation."""
        from conftest import ProductReviewFactory
        ProductReviewFactory(product=product, rating=5)
        ProductReviewFactory(product=product, rating=3)
        ProductReviewFactory(product=product, rating=4)
        
        # Refresh from DB
        product.refresh_from_db()
        assert product.average_rating == Decimal('4')

    def test_product_get_absolute_url(self, product):
        """Test product absolute URL."""
        url = product.get_absolute_url()
        assert product.slug in url

    def test_product_ordering(self):
        """Test products are ordered correctly."""
        from conftest import ProductFactory, CategoryFactory
        category = CategoryFactory()
        prod1 = ProductFactory(category=category, featured=True, name='A')
        prod2 = ProductFactory(category=category, featured=False, name='B')
        
        products = Product.objects.filter(category=category)
        assert products.first().featured is True

    def test_product_with_stock_availability(self, product):
        """Test stock availability."""
        assert product.is_in_stock is True
        assert product.stock > 0


@pytest.mark.django_db
class TestProductImage:
    """Test ProductImage model."""

    def test_product_image_creation(self):
        """Test creating product image."""
        from conftest import ProductImageFactory
        image = ProductImageFactory()
        assert image.product is not None


@pytest.mark.django_db
class TestProductReview:
    """Test ProductReview model."""

    def test_review_creation(self, user, product):
        """Test creating a review."""
        from conftest import ProductReviewFactory
        review = ProductReviewFactory(user=user, product=product, rating=5)
        assert review.rating == 5
        assert review.user == user
        assert review.product == product

    def test_review_rating_validation(self, user, product):
        """Test review rating choices."""
        from conftest import ProductReviewFactory
        review = ProductReviewFactory(user=user, product=product, rating=4)
        assert review.rating in [1, 2, 3, 4, 5]
