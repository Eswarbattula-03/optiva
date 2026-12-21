from django.conf import settings

from apps.cart.models import Cart, Wishlist
from apps.core.models import SiteSetting
from apps.products.models import Category


def optiva_globals(request):
    """Global template context for navbar, cart badge, wishlist badge, and settings."""
    cart_count = 0
    wishlist_count = 0
    try:
        if request.user.is_authenticated:
            cart = Cart.objects.filter(user=request.user).first()
            wishlist_count = Wishlist.objects.filter(user=request.user).count()
        else:
            session_key = request.session.session_key
            cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first() if session_key else None
        if cart:
            cart_count = cart.item_count
    except Exception:
        pass

    try:
        site_settings = SiteSetting.get_solo()
        nav_categories = Category.objects.filter(is_active=True)[:6]
    except Exception:
        site_settings = None
        nav_categories = []

    return {
        "site_settings": site_settings,
        "nav_categories": nav_categories,
        "cart_count": cart_count,
        "wishlist_count": wishlist_count,
        "razorpay_configured": bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET),
        "ai_configured": bool(settings.GEMINI_API_KEY or settings.OPENAI_API_KEY),
    }
