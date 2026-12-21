from django.urls import path

from . import api_views

urlpatterns = [
    path("products/", api_views.ProductListAPIView.as_view(), name="api-products"),
    path("products/<slug:slug>/", api_views.ProductDetailAPIView.as_view(), name="api-product-detail"),
    path("categories/", api_views.CategoryListAPIView.as_view(), name="api-categories"),
]
