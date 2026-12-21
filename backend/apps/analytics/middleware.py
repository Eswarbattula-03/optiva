from apps.analytics.models import SiteAnalytics


class AnalyticsTrackingMiddleware:
    """Lightweight page-view logger excluding static/media/admin/API chatter."""

    EXCLUDED_PREFIXES = ("/static/", "/media/", "/django-admin/", "/api/", "/favicon.ico", "/healthz")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if (
            request.method == "GET"
            and response.status_code == 200
            and not request.path.startswith(self.EXCLUDED_PREFIXES)
            and "text/html" in response.get("Content-Type", "")
        ):
            try:
                ua = request.META.get("HTTP_USER_AGENT", "").lower()
                if "mobile" in ua or "android" in ua or "iphone" in ua:
                    device = "mobile"
                elif "ipad" in ua or "tablet" in ua:
                    device = "tablet"
                else:
                    device = "desktop"
                SiteAnalytics.objects.create(
                    event_type="page_view",
                    path=request.path[:255],
                    user=request.user if request.user.is_authenticated else None,
                    session_key=request.session.session_key or "",
                    referrer=request.META.get("HTTP_REFERER", "")[:255],
                    device_type=device,
                )
            except Exception:
                pass
        return response
