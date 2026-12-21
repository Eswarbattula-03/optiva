from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.analytics.models import SiteAnalytics
from apps.core.mongo_store import log_analytics_event, log_user_activity
from apps.core.validators import format_inr
from apps.products.models import Product

from .models import CartItem, Coupon, Wishlist
from .services import get_or_create_cart


def _wants_json(request) -> bool:
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


def cart_view(request):
    cart = get_or_create_cart(request)
    items = cart.items.select_related("product", "product__category").prefetch_related("product__images")
    active_coupons = Coupon.objects.filter(is_active=True)[:4]
    return render(
        request,
        "cart/cart.html",
        {"cart": cart, "items": items, "active_coupons": active_coupons},
    )


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    if product.stock <= 0:
        msg = f"{product.name} is currently out of stock."
        if _wants_json(request):
            return JsonResponse({"ok": False, "message": msg}, status=400)
        messages.error(request, msg)
        return redirect(request.META.get("HTTP_REFERER", product.get_absolute_url()))

    try:
        qty = max(1, int(request.POST.get("quantity", 1)))
    except (TypeError, ValueError):
        qty = 1
    finish = request.POST.get("selected_finish", "").strip()[:60]
    cart = get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        selected_finish=finish,
        defaults={"quantity": min(qty, product.stock)},
    )
    if not created:
        item.quantity = min(item.quantity + qty, product.stock)
        item.save(update_fields=["quantity"])

    user_obj = request.user if request.user.is_authenticated else None
    user_id = user_obj.id if user_obj else None
    SiteAnalytics.objects.create(
        event_type="add_to_cart",
        path=request.path,
        user=user_obj,
        metadata={"product_id": product.id, "qty": qty},
    )
    log_user_activity(
        "add_to_cart",
        user_id=user_id,
        metadata={"source": "web", "product_id": product.id, "qty": qty},
        non_blocking=True,
    )
    log_analytics_event(
        "add_to_cart",
        path=request.path,
        user_id=user_id,
        metadata={"source": "web", "product_id": product.id, "qty": qty},
        non_blocking=True,
    )
    msg = f"Added {product.name} to your OPTIVA bag."
    if _wants_json(request):
        return JsonResponse(
            {
                "ok": True,
                "message": msg,
                "cart_count": cart.item_count,
                "subtotal": format_inr(cart.subtotal),
                "grand_total": format_inr(cart.grand_total),
            }
        )
    messages.success(request, msg)
    if request.POST.get("buy_now") == "1":
        return redirect("orders:checkout")
    return redirect("cart:view")


@require_POST
def update_cart_item(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    try:
        qty = int(request.POST.get("quantity", item.quantity))
    except (TypeError, ValueError):
        qty = item.quantity
    if qty <= 0:
        item.delete()
        msg = "Item removed from your bag."
    else:
        item.quantity = min(qty, max(item.product.stock, 1))
        item.save(update_fields=["quantity"])
        msg = "Quantity updated."
    if _wants_json(request):
        return JsonResponse(
            {
                "ok": True,
                "message": msg,
                "cart_count": cart.item_count,
                "subtotal": format_inr(cart.subtotal),
                "discount": format_inr(cart.discount_amount),
                "shipping": format_inr(cart.shipping_amount),
                "grand_total": format_inr(cart.grand_total),
            }
        )
    messages.success(request, msg)
    return redirect("cart:view")


@require_POST
def remove_cart_item(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    item.delete()
    messages.info(request, "Item removed from your bag.")
    return redirect("cart:view")


@require_POST
def apply_coupon(request):
    cart = get_or_create_cart(request)
    code = request.POST.get("code", "").strip().upper()
    if not code:
        messages.error(request, "Please enter a coupon code.")
        return redirect("cart:view")
    coupon = Coupon.objects.filter(code__iexact=code).first()
    if not coupon:
        messages.error(request, f"Coupon code '{code}' was not found.")
        return redirect("cart:view")
    ok, msg = coupon.is_valid_for(cart.subtotal)
    if not ok:
        messages.error(request, msg)
        return redirect("cart:view")
    cart.coupon = coupon
    cart.save(update_fields=["coupon"])
    messages.success(request, f"Coupon {coupon.code} applied! You save {format_inr(cart.discount_amount)}.")
    return redirect("cart:view")


@require_POST
def remove_coupon(request):
    cart = get_or_create_cart(request)
    cart.coupon = None
    cart.save(update_fields=["coupon"])
    messages.info(request, "Coupon removed.")
    return redirect("cart:view")


@login_required
def wishlist_view(request):
    items = (
        Wishlist.objects.filter(user=request.user)
        .select_related("product", "product__category")
        .prefetch_related("product__images")
    )
    return render(request, "cart/wishlist.html", {"items": items})


@login_required
@require_POST
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    obj = Wishlist.objects.filter(user=request.user, product=product).first()
    if obj:
        obj.delete()
        added = False
        msg = f"Removed {product.name} from your wishlist."
    else:
        Wishlist.objects.create(user=request.user, product=product)
        added = True
        msg = f"Saved {product.name} to your wishlist."
    log_user_activity(
        "wishlist_added" if added else "wishlist_removed",
        user_id=request.user.id,
        metadata={"source": "web", "product_id": product.id},
        non_blocking=True,
    )
    count = Wishlist.objects.filter(user=request.user).count()
    if _wants_json(request):
        return JsonResponse({"ok": True, "added": added, "wishlist_count": count, "message": msg})
    messages.success(request, msg)
    return redirect(request.META.get("HTTP_REFERER", "cart:wishlist"))
