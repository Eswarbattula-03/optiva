from django import forms

from .models import Category, Product, Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "title", "comment"]
        widgets = {
            "rating": forms.Select(
                choices=[(5, "5 — Exceptional"), (4, "4 — Great"), (3, "3 — Good"), (2, "2 — Fair"), (1, "1 — Poor")],
                attrs={"class": "optiva-input"},
            ),
            "title": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "Headline of your experience"}),
            "comment": forms.Textarea(
                attrs={"class": "optiva-input", "rows": 4, "placeholder": "Share your thoughts on build, optics, and performance..."}
            ),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "category", "name", "sku", "tagline", "short_description", "description",
            "price", "compare_at_price", "stock", "low_stock_threshold", "badge",
            "archetype", "primary_color", "weight", "warranty", "release_year",
            "is_featured", "is_new_arrival", "is_active",
        ]
        widgets = {
            "category": forms.Select(attrs={"class": "optiva-input"}),
            "name": forms.TextInput(attrs={"class": "optiva-input"}),
            "sku": forms.TextInput(attrs={"class": "optiva-input"}),
            "tagline": forms.TextInput(attrs={"class": "optiva-input"}),
            "short_description": forms.TextInput(attrs={"class": "optiva-input"}),
            "description": forms.Textarea(attrs={"class": "optiva-input", "rows": 5}),
            "price": forms.NumberInput(attrs={"class": "optiva-input", "step": "0.01"}),
            "compare_at_price": forms.NumberInput(attrs={"class": "optiva-input", "step": "0.01"}),
            "stock": forms.NumberInput(attrs={"class": "optiva-input"}),
            "low_stock_threshold": forms.NumberInput(attrs={"class": "optiva-input"}),
            "badge": forms.Select(attrs={"class": "optiva-input"}),
            "archetype": forms.Select(attrs={"class": "optiva-input"}),
            "primary_color": forms.TextInput(attrs={"class": "optiva-input", "type": "color"}),
            "weight": forms.TextInput(attrs={"class": "optiva-input"}),
            "warranty": forms.TextInput(attrs={"class": "optiva-input"}),
            "release_year": forms.NumberInput(attrs={"class": "optiva-input"}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "tagline", "description", "image", "icon_class", "display_order", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "optiva-input"}),
            "tagline": forms.TextInput(attrs={"class": "optiva-input"}),
            "description": forms.Textarea(attrs={"class": "optiva-input", "rows": 3}),
            "image": forms.FileInput(attrs={"class": "optiva-input", "accept": "image/*"}),
            "icon_class": forms.TextInput(attrs={"class": "optiva-input", "placeholder": "bi-badge-vr"}),
            "display_order": forms.NumberInput(attrs={"class": "optiva-input"}),
        }
