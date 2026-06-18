from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm

User = get_user_model()

INPUT_CLASSES = {
    'class': 'w-full rounded-3xl border border-stone-200 bg-stone-50 px-5 py-4 outline-none focus:border-amber-500'
}


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(INPUT_CLASSES)
        self.fields['password'].widget.attrs.update(INPUT_CLASSES)


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(label='Password', widget=forms.PasswordInput(attrs=INPUT_CLASSES))
    password_confirm = forms.CharField(label='Confirm password', widget=forms.PasswordInput(attrs=INPUT_CLASSES))

    class Meta:
        model = User
        fields = ('username', 'email')
        widgets = {
            'username': forms.TextInput(attrs=INPUT_CLASSES),
            'email': forms.EmailInput(attrs=INPUT_CLASSES),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', 'Passwords do not match.')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        widgets = {
            'first_name': forms.TextInput(attrs=INPUT_CLASSES),
            'last_name': forms.TextInput(attrs=INPUT_CLASSES),
            'email': forms.EmailInput(attrs=INPUT_CLASSES),
        }
