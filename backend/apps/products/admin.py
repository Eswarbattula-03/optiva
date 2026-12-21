from django.contrib import admin

from .models import Category, Product, Product3DModel, ProductFrame360, ProductImage, ProductVideo, Review


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductVideoInline(admin.TabularInline):
    model = ProductVideo
    extra = 0


class Product3DModelInline(admin.TabularInline):
    model = Product3DModel
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price", "stock", "is_featured", "is_active"]
    list_filter = ["category", "is_featured", "is_active", "archetype"]
    search_fields = ["name", "sku", "tagline"]
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductVideoInline, Product3DModelInline]


admin.site.register(Category)
admin.site.register(ProductImage)
admin.site.register(ProductVideo)
admin.site.register(Product3DModel)
admin.site.register(ProductFrame360)
admin.site.register(Review)
