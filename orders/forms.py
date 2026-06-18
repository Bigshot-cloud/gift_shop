from django import forms
from django.core.exceptions import ValidationError
from .models import DeliveryAddress, OrderFeedback

ORDER_TYPE_CHOICES = [
    ('standard', 'Standard order'),
    ('preorder', 'Preorder'),
    ('reservation', 'Reservation'),
]

PAYMENT_METHOD_CHOICES = [
    ('credit_card', 'Credit Card'),
    ('mobile_money', 'Mobile Money'),
    ('pay_on_delivery', 'Pay on Delivery'),
]

MOBILE_NETWORK_CHOICES = [
    ('', 'Select network'),
    ('mtn', 'MTN'),
    ('vodafone', 'Vodafone'),
    ('airteltigo', 'AirtelTigo'),
    ('other', 'Other'),
]


class DeliveryAddressForm(forms.ModelForm):
    order_type = forms.ChoiceField(
        choices=ORDER_TYPE_CHOICES,
        initial='standard',
        widget=forms.RadioSelect(attrs={'class': 'space-y-3'})
    )
    payment_method = forms.ChoiceField(
        choices=PAYMENT_METHOD_CHOICES,
        initial='credit_card',
        widget=forms.RadioSelect(attrs={'class': 'space-y-3'})
    )
    mobile_network = forms.ChoiceField(
        choices=MOBILE_NETWORK_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'})
    )
    mobile_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '+233 24 123 4567', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'})
    )

    class Meta:
        model = DeliveryAddress
        fields = ['full_name', 'phone', 'address', 'city', 'region', 'notes']
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Full name as it appears on delivery labels', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'}),
            'phone': forms.TextInput(attrs={'placeholder': '+44 7123 456789', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'}),
            'address': forms.TextInput(attrs={'placeholder': 'Street, house number, apartment, etc.', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'}),
            'city': forms.TextInput(attrs={'placeholder': 'Town or city', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'}),
            'region': forms.TextInput(attrs={'placeholder': 'County, state or region', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'}),
            'notes': forms.Textarea(attrs={'placeholder': 'Any delivery notes, access codes, or special requests', 'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500', 'rows': 3}),
        }

    def clean_full_name(self):
        full_name = self.cleaned_data.get('full_name')
        if not full_name:
            raise ValidationError("Full name is required")
        if len(full_name.strip()) < 2:
            raise ValidationError("Full name must be at least 2 characters long")
        return full_name.strip()

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if not phone:
            raise ValidationError("Phone number is required")

        # Remove spaces and check format
        phone = phone.replace(' ', '')
        if not phone.replace('+', '').replace('-', '').isdigit():
            raise ValidationError("Please enter a valid phone number")

        if len(phone) < 10:
            raise ValidationError("Phone number must be at least 10 digits")

        return phone

    def clean_address(self):
        address = self.cleaned_data.get('address')
        if not address:
            raise ValidationError("Address is required")
        if len(address.strip()) < 5:
            raise ValidationError("Please provide a complete address")
        return address.strip()

    def clean_city(self):
        city = self.cleaned_data.get('city')
        if not city:
            raise ValidationError("City is required")
        return city.strip()

    def clean_region(self):
        region = self.cleaned_data.get('region')
        if not region:
            raise ValidationError("Region is required")
        return region.strip()

    def clean_mobile_number(self):
        mobile_number = self.cleaned_data.get('mobile_number')
        if mobile_number:
            normalized = mobile_number.strip()
            normalized = normalized.replace(' ', '').replace('-', '')
            if not normalized.startswith('+') or not normalized[1:].isdigit():
                raise ValidationError("Enter a valid international mobile number, e.g. +233241234567")
            return normalized
        return mobile_number

    def clean(self):
        cleaned_data = super().clean()
        payment_method = cleaned_data.get('payment_method')
        mobile_network = cleaned_data.get('mobile_network')
        mobile_number = cleaned_data.get('mobile_number')

        if payment_method == 'mobile_money':
            if not mobile_network:
                self.add_error('mobile_network', 'Please choose your mobile money network.')
            if not mobile_number:
                self.add_error('mobile_number', 'Please enter the mobile number that will receive the payment request.')

        return cleaned_data


class OrderFeedbackForm(forms.ModelForm):
    class Meta:
        model = OrderFeedback
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(attrs={'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500'}),
            'comment': forms.Textarea(attrs={'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-4 py-3 text-stone-700 outline-none focus:border-amber-500', 'rows': 4}),
        }
