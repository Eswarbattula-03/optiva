from django.urls import path

from . import views

app_name = "analytics"

urlpatterns = [
    path("", views.admin_dashboard, name="dashboard"),
    path("analytics/", views.analytics_dashboard, name="analytics"),
    path("products/", views.manage_products, name="manage_products"),
    path("products/create/", views.product_create, name="product_create"),
    path("products/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("products/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("categories/", views.manage_categories, name="manage_categories"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
    path("orders/", views.manage_orders, name="manage_orders"),
    path("orders/<int:pk>/status/", views.update_order_status, name="update_order_status"),
    path("customers/", views.manage_customers, name="manage_customers"),
    path("payments/", views.manage_payments, name="manage_payments"),
    path("coupons/", views.manage_coupons, name="manage_coupons"),
    path("coupons/<int:pk>/toggle/", views.toggle_coupon, name="toggle_coupon"),
    path("content/", views.manage_content, name="manage_content"),
]
