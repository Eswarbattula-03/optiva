from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class ProductListAPIView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .prefetch_related("images", "videos", "models_3d")
        )
        q = self.request.query_params.get("q")
        category = self.request.query_params.get("category")
        featured = self.request.query_params.get("featured")
        sort = self.request.query_params.get("sort")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(tagline__icontains=q) | Q(description__icontains=q))
        if category:
            qs = qs.filter(category__slug=category)
        if featured == "1":
            qs = qs.filter(is_featured=True)
        if sort == "price_asc":
            qs = qs.order_by("price")
        elif sort == "price_desc":
            qs = qs.order_by("-price")
        return qs


class ProductDetailAPIView(generics.RetrieveAPIView):
    queryset = Product.objects.filter(is_active=True).select_related("category").prefetch_related(
        "images", "videos", "models_3d"
    )
    serializer_class = ProductSerializer
    lookup_field = "slug"
    permission_classes = [AllowAny]


class CategoryListAPIView(generics.ListAPIView):
    queryset = (
        Category.objects.filter(is_active=True)
        .annotate(product_count=Count("products", filter=Q(products__is_active=True)))
        .order_by("display_order", "name")
    )
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
