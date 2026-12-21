from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.products.models import Product


class Coupon(models.Model):
    DISCOUNT_TYPES = [
        ("percent", "Percentage (%)"),
        ("fixed", "Fixed Amount (₹)"),
    ]

    code = models.CharField(max_length=40, unique=True, db_index=True)
    description = models.CharField(max_length=200, blank=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default="percent")
    discount_value = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    min_order_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    max_discount_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    usage_limit = models.PositiveIntegerField(blank=True, null=True)
    used_count = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def is_valid_for(self, subtotal: Decimal) -> tuple[bool, str]:
        now = timezone.now()
        if not self.is_active:
            return False, "This coupon is no longer active."
        if self.valid_from and now < self.valid_from:
            return False, "This coupon is not active yet."
        if self.valid_until and now > self.valid_until:
            return False, "This coupon has expired."
        if self.usage_limit is not None and self.used_count >= self.usage_limit:
            return False, "This coupon has reached its maximum usage limit."
        if subtotal < self.min_order_amount:
            return False, f"Minimum order amount of ₹{int(self.min_order_amount):,} is required."
        return True, "Coupon applied successfully."

    def calculate_discount(self, subtotal: Decimal) -> Decimal:
        ok, _ = self.is_valid_for(subtotal)
        if not ok:
            return Decimal("0.00")
        if self.discount_type == "percent":
            discount = (subtotal * self.discount_value) / Decimal("100")
            if self.max_discount_amount is not None:
                discount = min(discount, self.max_discount_amount)
        else:
            discount = self.discount_value
        return min(discount, subtotal).quantize(Decimal("0.01"))


class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="carts", blank=True, null=True)
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Cart #{self.pk} ({self.user.username if self.user else self.session_key[:8]})"

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self) -> Decimal:
        return sum((item.line_total for item in self.items.select_related("product")), Decimal("0.00"))

    @property
    def discount_amount(self) -> Decimal:
        if self.coupon:
            return self.coupon.calculate_discount(self.subtotal)
        return Decimal("0.00")

    @property
    def shipping_amount(self) -> Decimal:
        # Free express shipping above ₹25,000
        sub = self.subtotal
        if sub == 0 or sub >= Decimal("25000"):
            return Decimal("0.00")
        return Decimal("499.00")

    @property
    def tax_amount(self) -> Decimal:
        # Included GST calculation (informational 18% inclusive breakdown)
        taxable = max(self.subtotal - self.discount_amount, Decimal("0.00"))
        return (taxable * Decimal("18") / Decimal("118")).quantize(Decimal("0.01"))

    @property
    def grand_total(self) -> Decimal:
        return max(self.subtotal - self.discount_amount + self.shipping_amount, Decimal("0.00")).quantize(
            Decimal("0.01")
        )


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    selected_finish = models.CharField(max_length=60, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("cart", "product", "selected_finish")
        ordering = ["added_at"]

    def __str__(self):
        return f"{self.quantity}× {self.product.name}"

    @property
    def line_total(self) -> Decimal:
        return (self.product.price * self.quantity).quantize(Decimal("0.01"))


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="wishlisted_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} ♥ {self.product.name}"
