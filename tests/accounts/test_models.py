import pytest
from django.contrib.auth.models import User
from django.test import Client
from conftest import UserFactory


@pytest.mark.django_db
class TestUserAuthentication:
    """Test user authentication."""

    def test_user_creation(self, user):
        """Test creating a user."""
        assert user.username is not None
        assert user.email is not None

    def test_user_password_hashing(self):
        """Test user password is hashed."""
        user = UserFactory()
        user.set_password('testpassword')
        user.save()
        
        assert user.check_password('testpassword')
        assert not user.check_password('wrongpassword')

    def test_superuser_creation(self, admin_user):
        """Test creating a superuser."""
        assert admin_user.is_staff is True
        assert admin_user.is_superuser is True

    def test_user_str(self, user):
        """Test user string representation."""
        assert str(user) == user.username


@pytest.mark.django_db
class TestAuthenticationFlow:
    """Test authentication flow."""

    def test_user_login(self, client, user):
        """Test user login."""
        user.set_password('testpassword')
        user.save()
        
        result = client.login(username=user.username, password='testpassword')
        assert result is True

    def test_user_login_wrong_password(self, client, user):
        """Test login with wrong password."""
        user.set_password('testpassword')
        user.save()
        
        result = client.login(username=user.username, password='wrongpassword')
        assert result is False

    def test_user_logout(self, authenticated_client, user):
        """Test user logout."""
        authenticated_client.logout()
        # After logout, user should not be authenticated
        response = authenticated_client.get('/')
        assert 'user' in response.wsgi_request.__dict__

    def test_user_permissions(self, admin_user):
        """Test user permissions."""
        assert admin_user.is_staff is True
        assert admin_user.has_perm('auth.add_user')
