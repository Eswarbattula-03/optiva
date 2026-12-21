from .models import Cart, CartItem


def get_or_create_cart(request) -> Cart:
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    if not request.session.session_key:
        request.session.create()
    cart, _ = Cart.objects.get_or_create(session_key=request.session.session_key, user__isnull=True)
    return cart


def merge_session_cart_into_user(session_key: str, user):
    if not session_key or not user.is_authenticated:
        return
    guest_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
    if not guest_cart:
        return
    user_cart, _ = Cart.objects.get_or_create(user=user)
    for item in guest_cart.items.select_related("product"):
        existing = CartItem.objects.filter(
            cart=user_cart, product=item.product, selected_finish=item.selected_finish
        ).first()
        if existing:
            new_qty = min(existing.quantity + item.quantity, max(item.product.stock, 1))
            existing.quantity = new_qty
            existing.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(
                cart=user_cart,
                product=item.product,
                quantity=min(item.quantity, max(item.product.stock, 1)),
                selected_finish=item.selected_finish,
            )
    if guest_cart.coupon and not user_cart.coupon:
        user_cart.coupon = guest_cart.coupon
        user_cart.save(update_fields=["coupon"])
    guest_cart.delete()
