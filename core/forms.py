from django import forms
from django.core.exceptions import ValidationError
from .models import NewsletterSubscription, Coupon


class NewsletterSubscriptionForm(forms.ModelForm):
    """Form for newsletter subscription"""

    class Meta:
        model = NewsletterSubscription
        fields = ['email', 'first_name', 'last_name']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-amber-500 focus:border-amber-500',
                'placeholder': 'Enter your email address'
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-amber-500 focus:border-amber-500',
                'placeholder': 'First name (optional)'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-amber-500 focus:border-amber-500',
                'placeholder': 'Last name (optional)'
            }),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if NewsletterSubscription.objects.filter(email=email, is_active=True).exists():
            raise ValidationError("This email is already subscribed to our newsletter.")
        return email


class SimpleNewsletterForm(forms.Form):
    """Simple form with just email for footer/quick signup"""
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'flex-1 px-4 py-2 border border-gray-300 rounded-l-md focus:ring-amber-500 focus:border-amber-500',
            'placeholder': 'Enter your email'
        })
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if NewsletterSubscription.objects.filter(email=email, is_active=True).exists():
            raise ValidationError("This email is already subscribed to our newsletter.")
        return email

    def save(self, source='footer'):
        """Save the subscription"""
        return NewsletterSubscription.objects.create(
            email=self.cleaned_data['email'],
            source=source,
            is_active=True
        )


class CouponForm(forms.Form):
    """Form for applying coupon codes"""
    code = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-amber-500 focus:border-amber-500 uppercase',
            'placeholder': 'Enter coupon code'
        })
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.order_total = kwargs.pop('order_total', 0)
        super().__init__(*args, **kwargs)

    def clean_code(self):
        code = self.cleaned_data.get('code', '').strip().upper()
        if not code:
            raise ValidationError("Please enter a coupon code")

        try:
            coupon = Coupon.objects.get(code=code, is_active=True)
        except Coupon.DoesNotExist:
            raise ValidationError("Invalid coupon code")

        # Validate coupon
        is_valid, message = coupon.is_valid(self.user, self.order_total)
        if not is_valid:
            raise ValidationError(message)

        self.coupon = coupon
        return code