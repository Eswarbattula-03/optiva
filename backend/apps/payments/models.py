from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models

from apps.orders.models import Order


class Payment(models.Model):
    PROVIDER_CHOICES = [
        ("razorpay", "Razorpay"),
        ("cod", "Cash on Delivery"),
    ]

    STATUS_CHOICES = [
        ("created", "Created"),
        ("authorized", "Authorized"),
        ("captured", "Captured / Paid"),
        ("failed", "Failed"),
        ("cod_pending", "COD Pending"),
        ("refunded", "Refunded"),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments")
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, default="razorpay")
    provider_order_id = models.CharField(max_length=120, blank=True, db_index=True)
    provider_payment_id = models.CharField(max_length=120, blank=True, db_index=True)
    provider_signature = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    currency = models.CharField(max_length=8, default="INR")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="created", db_index=True)
    failure_reason = models.TextField(blank=True)
    raw_metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment {self.provider} — {self.order.order_number} ({self.status})"


class Refund(models.Model):
    STATUS_CHOICES = [
        ("requested", "Requested"),
        ("processed", "Processed"),
        ("rejected", "Rejected"),
    ]

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="refunds")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="refunds")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField()
    provider_refund_id = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="requested")
    processed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="processed_refunds"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Refund ₹{self.amount} — {self.order.order_number}"
