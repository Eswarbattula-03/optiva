from django import forms

from .models import Order


class CheckoutForm(forms.Form):
    full_name = forms.CharField(
        max_length=120, widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Full Name"})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "optiva-input", "placeholder": "you@domain.com"})
    )
    phone = forms.CharField(
        max_length=25, widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "+91 98765 43210"})
    )
    shipping_line1 = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "House / Flat / Street Address"}),
    )
    shipping_line2 = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Landmark / Apartment (optional)"}),
    )
    shipping_city = forms.CharField(
        max_length=100, widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "City"})
    )
    shipping_state = forms.CharField(
        max_length=100, widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "State"})
    )
    shipping_postal_code = forms.CharField(
        max_length=20, widget=forms.TextInput(attrs={"class": "optiva-input", "placeholder": "PIN Code"})
    )
    shipping_country = forms.CharField(
        max_length=80, initial="India", widget=forms.TextInput(attrs={"class": "optiva-input"})
    )
    payment_method = forms.ChoiceField(
        choices=Order.PAYMENT_METHOD_CHOICES,
        initial="razorpay",
        widget=forms.RadioSelect(attrs={"class": "optiva-radio"}),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={"class": "optiva-input", "rows": 2, "placeholder": "Delivery instructions (optional)"}
        ),
    )
