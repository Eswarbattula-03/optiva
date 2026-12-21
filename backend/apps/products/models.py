from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.urls import reverse
from django.utils.text import slugify

from apps.core.validators import (
    validate_image_file,
    validate_model_file,
    validate_video_file,
)


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True, db_index=True)
    tagline = models.CharField(max_length=180, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    icon_class = models.CharField(max_length=60, default="bi-cpu")
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return f"{reverse('products:list')}?category={self.slug}"


class Product(models.Model):
    MODEL_ARCHETYPE_CHOICES = [
        ("headset", "Spatial Headset"),
        ("glasses", "AR Smart Glasses"),
        ("audio", "Spatial Audio Pods"),
        ("band", "Neural Band Wearable"),
        ("dock", "HoloDock Station"),
        ("ring", "Optic Ring Controller"),
    ]

    BADGE_CHOICES = [
        ("", "None"),
        ("NEW", "New"),
        ("FLAGSHIP", "Flagship"),
        ("LIMITED", "Limited Edition"),
        ("PRO", "Pro Series"),
    ]

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=180, db_index=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True, db_index=True)
    sku = models.CharField(max_length=64, unique=True, db_index=True)
    tagline = models.CharField(max_length=240, blank=True)
    short_description = models.CharField(max_length=320)
    description = models.TextField()
    price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    compare_at_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    stock = models.PositiveIntegerField(default=10, db_index=True)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    badge = models.CharField(max_length=20, choices=BADGE_CHOICES, blank=True)
    archetype = models.CharField(
        max_length=20,
        choices=MODEL_ARCHETYPE_CHOICES,
        default="headset",
        help_text="Selects the interactive procedural 3D hardware model when no custom GLB is uploaded.",
    )
    primary_color = models.CharField(max_length=30, default="#0a84ff")
    available_finishes = models.JSONField(
        default=list,
        blank=True,
        help_text="List of finishes, e.g. [{\"name\": \"Titanium Silver\", \"hex\": \"#c9ced6\"}]",
    )
    specifications = models.JSONField(
        default=dict,
        blank=True,
        help_text="Technical specification key-value pairs.",
    )
    highlights = models.JSONField(
        default=list,
        blank=True,
        help_text="Key feature highlights list.",
    )
    warranty = models.CharField(max_length=120, default="2-Year OPTIVA Care+ Warranty")
    weight = models.CharField(max_length=60, blank=True, default="420 g")
    release_year = models.PositiveIntegerField(default=2026)
    is_featured = models.BooleanField(default=False, db_index=True)
    is_new_arrival = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    views_count = models.PositiveIntegerField(default=0)
    sold_count = models.PositiveIntegerField(default=0, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]
        indexes = [
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["price", "is_active"]),
            models.Index(fields=["-sold_count"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("products:detail", kwargs={"slug": self.slug})

    @property
    def primary_image(self):
        img = self.images.filter(is_primary=True).first()
        return img or self.images.first()

    @property
    def primary_3d_model(self):
        return self.models_3d.filter(is_active=True).first()

    @property
    def discount_percent(self) -> int:
        if self.compare_at_price and self.compare_at_price > self.price and self.compare_at_price > 0:
            return int(round((1 - float(self.price) / float(self.compare_at_price)) * 100))
        return 0

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    @property
    def is_low_stock(self) -> bool:
        return 0 < self.stock <= self.low_stock_threshold

    @property
    def average_rating(self) -> float:
        agg = self.reviews.filter(is_approved=True).aggregate(avg=Avg("rating"))["avg"]
        return round(float(agg), 1) if agg else 0.0

    @property
    def review_count(self) -> int:
        return self.reviews.filter(is_approved=True).count()


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/images/", validators=[validate_image_file])
    alt_text = models.CharField(max_length=180, blank=True)
    caption = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False, db_index=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "display_order", "id"]

    def __str__(self):
        return f"Image for {self.product.name} (#{self.pk})"

    def save(self, *args, **kwargs):
        if self.is_primary:
            ProductImage.objects.filter(product=self.product, is_primary=True).exclude(
                pk=self.pk
            ).update(is_primary=False)
        super().save(*args, **kwargs)


class ProductVideo(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="videos")
    title = models.CharField(max_length=160)
    video_file = models.FileField(
        upload_to="products/videos/",
        blank=True,
        null=True,
        validators=[validate_video_file],
    )
    external_url = models.URLField(blank=True, help_text="Optional hosted MP4/WebM or YouTube embed URL.")
    poster_image = models.ImageField(
        upload_to="products/video_posters/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_featured", "display_order", "id"]

    def __str__(self):
        return f"{self.product.name} — {self.title}"


class Product3DModel(models.Model):
    FORMAT_CHOICES = [
        ("glb", "GLB (Binary glTF)"),
        ("gltf", "GLTF"),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="models_3d")
    title = models.CharField(max_length=140, default="Interactive 3D Model")
    model_file = models.FileField(upload_to="products/models_3d/", validators=[validate_model_file])
    file_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default="glb")
    poster_image = models.ImageField(
        upload_to="products/model_posters/",
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    hotspots = models.JSONField(
        default=list,
        blank=True,
        help_text="JSON array of {label, description, position: [x,y,z]}.",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_active", "-created_at"]
        verbose_name = "Product 3D Model"
        verbose_name_plural = "Product 3D Models"

    def __str__(self):
        return f"3D Model: {self.product.name} ({self.file_format.upper()})"


class ProductFrame360(models.Model):
    """360-degree image sequence frame for scroll-controlled or drag rotation."""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="frames_360")
    image = models.ImageField(upload_to="products/frames_360/", validators=[validate_image_file])
    frame_index = models.PositiveIntegerField(default=0, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["frame_index", "id"]
        verbose_name = "360° Frame"
        verbose_name_plural = "360° Frames"

    def __str__(self):
        return f"{self.product.name} — Frame {self.frame_index}"


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="product_reviews")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=160)
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("product", "user")

    def __str__(self):
        return f"{self.product.name} — {self.rating}★ by {self.user.username}"
