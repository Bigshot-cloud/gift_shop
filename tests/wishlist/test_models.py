import pytest
from wishlist.models import Wishlist
from conftest import WishlistFactory, ProductFactory, UserFactory


@pytest.mark.django_db
class TestWishlist:
    """Test Wishlist model."""

    def test_wishlist_creation(self, user):
        """Test creating a wishlist."""
        wishlist = WishlistFactory(user=user)
        assert wishlist.user == user

    def test_wishlist_str(self, wishlist):
        """Test wishlist string representation."""
        assert 'Wishlist' in str(wishlist)
        assert wishlist.user.username in str(wishlist)

    def test_wishlist_count_empty(self, user):
        """Test wishlist count when empty."""
        wishlist = WishlistFactory(user=user)
        assert wishlist.count == 0

    def test_wishlist_count_with_items(self, wishlist):
        """Test wishlist count with items."""
        assert wishlist.count == 3

    def test_add_product_to_wishlist(self, user):
        """Test adding product to wishlist."""
        wishlist = WishlistFactory(user=user)
        product = ProductFactory()
        
        wishlist.products.add(product)
        assert wishlist.products.filter(id=product.id).exists()

    def test_remove_product_from_wishlist(self, wishlist):
        """Test removing product from wishlist."""
        product = wishlist.products.first()
        wishlist.products.remove(product)
        
        assert not wishlist.products.filter(id=product.id).exists()

    def test_multiple_products_in_wishlist(self, user):
        """Test multiple products in wishlist."""
        wishlist = WishlistFactory(user=user)
        products = ProductFactory.create_batch(5)
        
        for product in products:
            wishlist.products.add(product)
        
        assert wishlist.count == 5

    def test_wishlist_unique_per_user(self):
        """Test wishlist is unique per user."""
        user = UserFactory()
        wishlist1, created = Wishlist.objects.get_or_create(user=user)
        wishlist2, created = Wishlist.objects.get_or_create(user=user)
        
        assert wishlist1.id == wishlist2.id

    def test_wishlist_cascade_delete(self):
        """Test wishlist is deleted when user is deleted."""
        user = UserFactory()
        wishlist = WishlistFactory(user=user)
        wishlist_id = wishlist.id
        
        user.delete()
        
        assert not Wishlist.objects.filter(id=wishlist_id).exists()
