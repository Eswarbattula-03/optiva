from django.urls import path

from . import views

app_name = "products"

urlpatterns = [
    path("", views.product_list, name="list"),
    path("categories/", views.categories_view, name="categories"),
    path("compare/", views.compare_products, name="compare"),
    path("compare/toggle/<int:product_id>/", views.toggle_compare, name="toggle_compare"),
    path("<slug:slug>/", views.product_detail, name="detail"),
    path("<slug:slug>/review/", views.add_review, name="add_review"),
]
