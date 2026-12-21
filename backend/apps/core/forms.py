from django import forms

from .models import ContactMessage, Newsletter


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Your full name"}),
            "email": forms.EmailInput(attrs={"class": "optiva-input", "placeholder": "you@domain.com"}),
            "phone": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "+91 98765 43210"}),
            "subject": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "How can we help?"}),
            "message": forms.Textarea(
                attrs={"class": "optiva-input", "rows": 5, "placeholder": "Tell us about your inquiry..."}
            ),
        }


class NewsletterForm(forms.ModelForm):
    class Meta:
        model = Newsletter
        fields = ["email"]
        widgets = {
            "email": forms.EmailInput(
                attrs={"class": "optiva-input", "placeholder": "Enter your email address"}
            )
        }
