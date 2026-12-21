"""Root URL configuration for OPTIVA TECHNOLOGIES."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from apps.core.health import healthz
from apps.core.media_views import serve_media_video

urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("django-admin/", admin.site.urls),
    path("", include("apps.core.urls", namespace="core")),
    path("accounts/", include("apps.accounts.urls", namespace="accounts")),
    path("products/", include("apps.products.urls", namespace="products")),
    path("cart/", include("apps.cart.urls", namespace="cart")),
    path("orders/", include("apps.orders.urls", namespace="orders")),
    path("payments/", include("apps.payments.urls", namespace="payments")),
    path("assistant/", include("apps.assistant.urls", namespace="assistant")),
    path("dashboard/", include("apps.analytics.urls", namespace="analytics")),
    path("media-studio/", include("apps.media_studio.urls", namespace="media_studio")),
    path("app/", include("apps.optiva_app.urls", namespace="optiva_app")),
    # REST API endpoints
    path("api/", include("apps.products.api_urls")),
    path("api/cart/", include("apps.cart.api_urls")),
    path("api/assistant/", include("apps.assistant.api_urls")),
    path("api/mobile/", include("apps.optiva_app.api_urls")),
]

if settings.DEBUG or getattr(settings, "SERVE_MEDIA_IN_PROD", False):
    urlpatterns += [
        re_path(r"^media/(?P<path>.+\.(?:mp4|webm|mov))$", serve_media_video, name="serve_media_video"),
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

# Customize Django Admin branding
admin.site.site_header = "OPTIVA TECHNOLOGIES — Administration"
admin.site.site_title = "OPTIVA Admin"
admin.site.index_title = "Experience Beyond Reality — Platform Management"
