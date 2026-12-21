from django.contrib.auth.models import User
from django.db import models


class SiteAnalytics(models.Model):
    EVENT_CHOICES = [
        ("page_view", "Page View"),
        ("product_view", "Product View"),
        ("add_to_cart", "Add to Cart"),
        ("checkout_start", "Checkout Started"),
        ("purchase", "Purchase"),
        ("search", "Search"),
        ("ai_query", "AI Assistant Query"),
    ]

    event_type = models.CharField(max_length=30, choices=EVENT_CHOICES, default="page_view", db_index=True)
    path = models.CharField(max_length=255, db_index=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    session_key = models.CharField(max_length=64, blank=True)
    referrer = models.CharField(max_length=255, blank=True)
    device_type = models.CharField(max_length=30, default="desktop")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Site Analytics Event"
        verbose_name_plural = "Site Analytics Events"
        indexes = [
            models.Index(fields=["event_type", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.event_type}: {self.path}"
