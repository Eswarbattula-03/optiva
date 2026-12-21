from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Address, CustomerProfile


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=60,
        required=True,
        widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "First name"}),
    )
    last_name = forms.CharField(
        max_length=60,
        required=True,
        widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Last name"}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "optiva-input", "placeholder": "you@domain.com"}),
    )
    phone = forms.CharField(
        max_length=25,
        required=False,
        widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "+91 98765 43210"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "phone", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"class": "optiva-input", "placeholder": "Choose username"})
        self.fields["password1"].widget.attrs.update({"class": "optiva-input", "placeholder": "Create password"})
        self.fields["password2"].widget.attrs.update({"class": "optiva-input", "placeholder": "Confirm password"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class OptivaLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Username or email"})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "optiva-input", "placeholder": "Password"})
    )


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=60, required=False, widget=forms.TextInput(attrs={"class": "optiva-input"})
    )
    last_name = forms.CharField(
        max_length=60, required=False, widget=forms.TextInput(attrs={"class": "optiva-input"})
    )
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={"class": "optiva-input"}))

    class Meta:
        model = CustomerProfile
        fields = ["phone", "date_of_birth", "avatar", "newsletter_opt_in"]
        widgets = {
            "phone": forms.TextInput(attrs={"class": "optiva-input"}),
            "date_of_birth": forms.DateInput(attrs={"class": "optiva-input", "type": "date"}),
            "avatar": forms.FileInput(attrs={"class": "optiva-input", "accept": "image/*"}),
            "newsletter_opt_in": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = [
            "full_name",
            "phone",
            "address_type",
            "line1",
            "line2",
            "city",
            "state",
            "postal_code",
            "country",
            "is_default",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Recipient full name"}),
            "phone": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "+91 98765 43210"}),
            "address_type": forms.Select(attrs={"class": "optiva-input"}),
            "line1": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "House / Flat / Street"}),
            "line2": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Landmark / Area (optional)"}),
            "city": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "City"}),
            "state": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "State"}),
            "postal_code": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "PIN Code"}),
            "country": forms.TextInput(attrs={"class": "optiva-input"}),
            "is_default": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
