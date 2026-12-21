from django.urls import path

from . import api_views

urlpatterns = [
    path("auth/login/", api_views.mobile_login, name="mobile-login"),
    path("auth/register/", api_views.mobile_register, name="mobile-register"),
    path("auth/logout/", api_views.mobile_logout, name="mobile-logout"),
    path("auth/me/", api_views.mobile_me, name="mobile-me"),
    path("dashboard/", api_views.mobile_dashboard, name="mobile-dashboard"),
    path("devices/", api_views.mobile_devices, name="mobile-devices"),
    path("devices/<int:pk>/", api_views.mobile_device_detail, name="mobile-device-detail"),
    path("workspace/", api_views.mobile_workspace, name="mobile-workspace"),
    path("workspace/<int:pk>/", api_views.mobile_workspace_detail, name="mobile-workspace-detail"),
    path("cinema/", api_views.mobile_cinema, name="mobile-cinema"),
    path("products/", api_views.mobile_products, name="mobile-products"),
    path("cart/", api_views.mobile_cart, name="mobile-cart"),
    path("checkout/", api_views.mobile_checkout, name="mobile-checkout"),
    path("orders/", api_views.mobile_orders, name="mobile-orders"),
    path("cloud/", api_views.mobile_cloud, name="mobile-cloud"),
    path("cloud/<int:pk>/", api_views.mobile_cloud_delete, name="mobile-cloud-delete"),
    path("assistant/chat/", api_views.mobile_assistant_chat, name="mobile-assistant-chat"),
]
