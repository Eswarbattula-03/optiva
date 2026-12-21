from django.db import models

from .validators import validate_image_file, validate_video_file


class ContactMessage(models.Model):
    STATUS_CHOICES = [
        ("new", "New"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
    ]

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=25, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contact Message"
        verbose_name_plural = "Contact Messages"

    def __str__(self):
        return f"{self.name} — {self.subject}"


class Newsletter(models.Model):
    email = models.EmailField(unique=True, db_index=True)
    is_active = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-subscribed_at"]
        verbose_name = "Newsletter Subscriber"
        verbose_name_plural = "Newsletter Subscribers"

    def __str__(self):
        return self.email


class HeroBanner(models.Model):
    PLACEMENT_CHOICES = [
        ("home_hero", "Homepage Hero"),
        ("home_showcase", "Homepage Showcase"),
        ("products_banner", "Products Banner"),
        ("technology_banner", "Technology Banner"),
        ("experience_banner", "Experience Banner"),
    ]

    title = models.CharField(max_length=180)
    subtitle = models.CharField(max_length=320, blank=True)
    eyebrow = models.CharField(max_length=80, blank=True, default="OPTIVA TECHNOLOGIES")
    placement = models.CharField(max_length=40, choices=PLACEMENT_CHOICES, default="home_hero", db_index=True)
    image = models.ImageField(
        upload_to="banners/images/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    video = models.FileField(
        upload_to="banners/videos/",
        blank=True,
        null=True,
        validators=[validate_video_file],
    )
    cta_text = models.CharField(max_length=60, default="Explore OPTIVA")
    cta_url = models.CharField(max_length=255, default="/products/")
    secondary_cta_text = models.CharField(max_length=60, blank=True, default="Experience 3D")
    secondary_cta_url = models.CharField(max_length=255, blank=True, default="/experience/")
    is_active = models.BooleanField(default=True, db_index=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "-updated_at"]
        verbose_name = "Website Banner / Hero Video"
        verbose_name_plural = "Website Banners & Hero Videos"

    def __str__(self):
        return f"[{self.get_placement_display()}] {self.title}"


class Testimonial(models.Model):
    author_name = models.CharField(max_length=120)
    author_role = models.CharField(max_length=140, blank=True)
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(default=5)
    product_name = models.CharField(max_length=120, blank=True)
    is_featured = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]

    def __str__(self):
        return f"{self.author_name} ({self.rating}/5)"


class SiteSetting(models.Model):
    """Editable homepage/site content managed from Admin Control Center."""
    site_name = models.CharField(max_length=100, default="OPTIVA TECHNOLOGIES")
    tagline = models.CharField(max_length=160, default="EXPERIENCE BEYOND REALITY.")
    announcement_text = models.CharField(
        max_length=240,
        blank=True,
        default="Free express shipping across India • Use code OPTIVA10 for 10% off your first spatial device.",
    )
    hero_headline = models.CharField(max_length=160, default="Reality, Redefined.")
    hero_subheadline = models.CharField(
        max_length=320,
        default="Spatial computing hardware engineered with aerospace-grade titanium, micro-OLED optics, and neural intelligence.",
    )
    innovation_headline = models.CharField(max_length=180, default="Optical Precision Meets Neural Intelligence.")
    innovation_body = models.TextField(
        default="Every OPTIVA device fuses dual 4K micro-OLED panels, sub-millimeter spatial tracking, and our custom Neural Core processor inside a featherlight titanium chassis."
    )
    support_email = models.EmailField(default="concierge@optiva.tech")
    support_phone = models.CharField(max_length=30, default="+91 1800 102 6784")
    headquarters = models.CharField(max_length=200, default="OPTIVA Tower, Cyber City, Bengaluru, India")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site Setting"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return self.site_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
