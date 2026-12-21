from rest_framework import serializers

from .models import Category, Product, Product3DModel, ProductImage, ProductVideo, Review


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "tagline", "description", "icon_class", "image", "product_count"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "caption", "is_primary", "display_order"]


class ProductVideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVideo
        fields = ["id", "title", "video_file", "external_url", "poster_image", "is_featured"]


class Product3DModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product3DModel
        fields = ["id", "title", "model_file", "file_format", "poster_image", "hotspots", "is_active"]


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["id", "user_name", "rating", "title", "comment", "is_verified_purchase", "created_at"]

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    videos = ProductVideoSerializer(many=True, read_only=True)
    models_3d = Product3DModelSerializer(many=True, read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)
    url = serializers.CharField(source="get_absolute_url", read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "sku", "category", "tagline", "short_description",
            "description", "price", "compare_at_price", "discount_percent", "stock",
            "badge", "archetype", "primary_color", "available_finishes", "specifications",
            "highlights", "warranty", "weight", "release_year", "is_featured",
            "is_new_arrival", "average_rating", "review_count", "sold_count",
            "images", "videos", "models_3d", "url",
        ]
