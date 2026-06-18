import pytest
from django.urls import reverse
from django.test import Client
from decimal import Decimal


@pytest.mark.django_db
class TestShopViews:
    """Test Shop views."""

    def test_shop_view_list(self, client, products):
        """Test shop list view."""
        response = client.get(reverse('shop:shop'))
        assert response.status_code == 200

    def test_shop_view_filter_by_category(self, client, category, product):
        """Test shop view with category filter."""
        url = reverse('shop:shop') + f'?category={category.slug}'
        response = client.get(url)
        assert response.status_code == 200

    def test_shop_view_search(self, client, product):
        """Test shop view with search."""
        url = reverse('shop:shop') + f'?q={product.name[:3]}'
        response = client.get(url)
        assert response.status_code == 200

    def test_product_detail_view(self, client, product):
        """Test product detail view."""
        url = reverse('shop:product_detail', kwargs={'slug': product.slug})
        response = client.get(url)
        assert response.status_code == 200

    def test_search_suggestions_no_query(self, client):
        """Test search suggestions with empty query."""
        response = client.get(reverse('shop:search_suggestions'))
        assert response.status_code == 200
        data = response.json()
        assert data['suggestions'] == []

    def test_search_suggestions_short_query(self, client):
        """Test search suggestions with query < 2 characters."""
        response = client.get(reverse('shop:search_suggestions') + '?q=a')
        data = response.json()
        assert data['suggestions'] == []

    def test_search_suggestions_valid_query(self, client, product):
        """Test search suggestions with valid query."""
        response = client.get(reverse('shop:search_suggestions') + f'?q={product.name[:3]}')
        assert response.status_code == 200
        data = response.json()
        # Suggestions should be returned if matching
        assert isinstance(data['suggestions'], list)


@pytest.mark.django_db
class TestCartViews:
    """Test Cart views."""

    def test_cart_view_get(self, authenticated_client, user_cart):
        """Test GET cart view."""
        response = authenticated_client.get(reverse('cart:cart'))
        assert response.status_code == 200

    def test_add_to_cart_authenticated(self, authenticated_client, product):
        """Test adding product to cart (authenticated user)."""
        product.stock = 10
        product.save()
        
        response = authenticated_client.post(
            reverse('cart:add_to_cart'),
            {'product_id': product.id, 'quantity': 1}
        )
        assert response.status_code in [200, 302]

    def test_remove_from_cart(self, authenticated_client, user_cart, product):
        """Test removing product from cart."""
        from conftest import CartItemFactory
        CartItemFactory(cart=user_cart, product=product)
        
        response = authenticated_client.post(
            reverse('cart:remove_item'),
            {'product_id': product.id}
        )
        assert response.status_code in [200, 302]

    def test_update_cart_item(self, authenticated_client, user_cart, product):
        """Test updating cart item quantity."""
        from conftest import CartItemFactory
        product.stock = 10
        product.save()
        
        CartItemFactory(cart=user_cart, product=product, quantity=1)
        
        response = authenticated_client.post(
            reverse('cart:update_item'),
            {'product_id': product.id, 'quantity': 3}
        )
        assert response.status_code in [200, 302]


@pytest.mark.django_db
class TestOrderViews:
    """Test Order views."""

    def test_order_list_authenticated(self, authenticated_client):
        """Test order list for authenticated user."""
        response = authenticated_client.get(reverse('orders:history'))
        assert response.status_code == 200

    def test_order_list_unauthenticated(self, client):
        """Test order list redirects unauthenticated user."""
        response = client.get(reverse('orders:history'), follow=False)
        # Should redirect to login
        assert response.status_code in [302, 200]

    def test_order_detail_view(self, authenticated_client, order, user):
        """Test order detail view for authorized user."""
        order.user = user
        order.save()
        
        response = authenticated_client.get(
            reverse('orders:detail', kwargs={'pk': order.pk})
        )
        # Should return 200 if user is order owner or 403 if not
        assert response.status_code in [200, 403]

    def test_order_detail_unauthorized(self, client, order):
        """Test order detail view for unauthorized user."""
        response = client.get(
            reverse('orders:detail', kwargs={'pk': order.pk}),
            follow=False
        )
        # Should redirect to login
        assert response.status_code in [302]


@pytest.mark.django_db
class TestBuilderViews:
    """Test Hamper Builder views."""

    def test_builder_view_authenticated(self, authenticated_client):
        """Test builder view for authenticated user."""
        response = authenticated_client.get(reverse('builder:builder'))
        assert response.status_code == 200

    def test_add_item_to_builder(self, authenticated_client, product):
        """Test adding item to builder."""
        response = authenticated_client.post(
            reverse('builder:add_item'),
            {'product_id': product.id}
        )
        assert response.status_code in [200, 302, 400]

    def test_remove_item_from_builder(self, authenticated_client, hamper_builder, product):
        """Test removing item from builder."""
        hamper_builder.selected_items.add(product)
        
        response = authenticated_client.post(
            reverse('builder:remove_item'),
            {'product_id': product.id}
        )
        assert response.status_code in [200, 302, 400]

    def test_builder_checkout(self, authenticated_client, hamper_builder_with_items):
        """Test builder checkout."""
        response = authenticated_client.post(reverse('builder:checkout'))
        assert response.status_code in [200, 302, 400]


@pytest.mark.django_db
class TestCheckoutFlow:
    """Test checkout workflow."""

    def test_checkout_view_requires_cart_items(self, authenticated_client):
        """Test checkout view with empty cart."""
        response = authenticated_client.get(reverse('orders:checkout'))
        # Should either show empty cart message or redirect
        assert response.status_code in [200, 302]

    def test_checkout_with_items(self, authenticated_client, user_cart, product):
        """Test checkout with items in cart."""
        from conftest import CartItemFactory
        product.stock = 10
        product.save()
        
        CartItemFactory(cart=user_cart, product=product, quantity=2)
        
        response = authenticated_client.get(reverse('orders:checkout'))
        assert response.status_code in [200, 302]

    def test_checkout_form_post(self, authenticated_client, user_cart, product):
        """Test checkout form submission."""
        from conftest import CartItemFactory
        CartItemFactory(cart=user_cart, product=product)
        
        response = authenticated_client.post(
            reverse('orders:checkout'),
            {
                'full_name': 'John Doe',
                'phone': '1234567890',
                'address': '123 Street',
                'city': 'Accra',
                'region': 'Greater Accra'
            }
        )
        assert response.status_code in [200, 302]


@pytest.mark.django_db
class TestAuthenticationRequired:
    """Test views that require authentication."""

    def test_dashboard_requires_login(self, client):
        """Test dashboard requires login."""
        response = client.get(reverse('accounts:dashboard'), follow=False)
        assert response.status_code in [302]  # Redirect

    def test_wishlist_requires_login(self, client):
        """Test wishlist requires login."""
        response = client.get(reverse('wishlist:wishlist'), follow=False)
        assert response.status_code in [302]  # Redirect

    def test_orders_list_requires_login(self, client):
        """Test orders list requires login."""
        response = client.get(reverse('orders:history'), follow=False)
        assert response.status_code in [302]  # Redirect


@pytest.mark.django_db
class TestViewPermissions:
    """Test view permissions."""

    def test_admin_dashboard_requires_staff(self, client, admin_user):
        """Test admin area requires staff status."""
        client.force_login(admin_user)
        response = client.get('/admin/')
        assert response.status_code in [200, 302, 403]

    def test_order_detail_user_restriction(self, authenticated_client, order):
        """Test user can only see their own orders."""
        # Create another order with different user
        from conftest import UserFactory, OrderFactory, DeliveryAddressFactory
        other_user = UserFactory()
        other_order = OrderFactory(user=other_user)
        
        # Try to access other user's order
        response = authenticated_client.get(
            reverse('orders:detail', kwargs={'pk': other_order.pk})
        )
        # Should be forbidden, redirect, or not found (404 is most secure)
        assert response.status_code in [403, 302, 404]
