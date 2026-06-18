import pytest
from django.core.exceptions import ValidationError
from orders.forms import DeliveryAddressForm
from orders.models import DeliveryAddress


@pytest.mark.django_db
class TestDeliveryAddressForm:
    """Test DeliveryAddressForm."""

    def test_valid_form(self):
        """Test valid delivery address form."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233501234567',
            'address': '123 Main Street, Accra',
            'city': 'Accra',
            'region': 'Greater Accra',
            'notes': 'Please knock twice'
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()

    def test_missing_required_fields(self):
        """Test form with missing required fields."""
        form_data = {
            'full_name': '',
            'phone': '',
            'address': '',
            'city': '',
            'region': ''
        }
        form = DeliveryAddressForm(data=form_data)
        assert not form.is_valid()

    def test_full_name_validation(self):
        """Test full name validation."""
        form_data = {
            'full_name': 'J',  # Too short
            'phone': '+233501234567',
            'address': '123 Main Street',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert not form.is_valid()
        assert 'full_name' in form.errors

    def test_phone_validation_invalid_format(self):
        """Test phone validation with invalid format."""
        form_data = {
            'full_name': 'John Doe',
            'phone': 'abc123',  # Invalid format
            'address': '123 Main Street',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert not form.is_valid()

    def test_phone_validation_too_short(self):
        """Test phone validation with too few digits."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '12345',  # Too short
            'address': '123 Main Street',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert not form.is_valid()

    def test_phone_with_spaces(self):
        """Test phone number with spaces is handled."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233 50 123 4567',  # With spaces
            'address': '123 Main Street',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()

    def test_address_validation_too_short(self):
        """Test address validation with too short address."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233501234567',
            'address': '123',  # Too short
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert not form.is_valid()

    def test_form_save(self, user):
        """Test form saves to database."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233501234567',
            'address': '123 Main Street, Accra',
            'city': 'Accra',
            'region': 'Greater Accra',
            'notes': 'Please knock twice'
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()
        
        address = form.save(commit=False)
        address.user = user
        address.save()
        
        assert DeliveryAddress.objects.filter(id=address.id).exists()

    def test_form_with_optional_notes(self):
        """Test form with optional notes field."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233501234567',
            'address': '123 Main Street, Accra',
            'city': 'Accra',
            'region': 'Greater Accra',
            'notes': ''  # Optional
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()


@pytest.mark.django_db
class TestFormValidation:
    """Test form validation edge cases."""

    def test_full_name_with_spaces(self):
        """Test full name with extra spaces is trimmed."""
        form_data = {
            'full_name': '  John Doe  ',
            'phone': '+233501234567',
            'address': '123 Main Street, Accra',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()
        assert form.cleaned_data['full_name'] == 'John Doe'

    def test_phone_with_dashes(self):
        """Test phone number with dashes."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233-50-1234567',
            'address': '123 Main Street, Accra',
            'city': 'Accra',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()

    def test_city_with_spaces_trimmed(self):
        """Test city with extra spaces is trimmed."""
        form_data = {
            'full_name': 'John Doe',
            'phone': '+233501234567',
            'address': '123 Main Street, Accra',
            'city': '  Accra  ',
            'region': 'Greater Accra'
        }
        form = DeliveryAddressForm(data=form_data)
        assert form.is_valid()
        assert form.cleaned_data['city'] == 'Accra'
