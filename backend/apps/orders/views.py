from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import Address
from apps.analytics.models import SiteAnalytics
from apps.cart.models import Coupon
from apps.cart.services import get_or_create_cart
from apps.core.mongo_store import log_analytics_event, log_user_activity
from apps.payments.models import Payment
from apps.products.models import Product

from .forms import CheckoutForm
from .models import Order, OrderItem


def checkout(request):
    cart = get_or_create_cart(request)
    items = list(cart.items.select_related("product"))
    if not items:
        messages.warning(request, "Your OPTIVA bag is empty. Add a product before checking out.")
        return redirect("products:list")

    user_obj = request.user if request.user.is_authenticated else None
    SiteAnalytics.objects.create(
        event_type="checkout_start",
        path=request.path,
        user=user_obj,
        metadata={"cart_total": float(cart.grand_total)},
    )
    log_analytics_event(
        "checkout_start",
        path=request.path,
        user_id=user_obj.id if user_obj else None,
        metadata={"source": "web", "cart_total": float(cart.grand_total)},
        non_blocking=True,
    )

    saved_addresses = Address.objects.filter(user=request.user) if request.user.is_authenticated else []
    default_addr = saved_addresses[0] if saved_addresses else None

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Verify stock inside atomic transaction
            with transaction.atomic():
                for item in items:
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    if product.stock < item.quantity:
                        messages.error(
                            request,
                            f"Insufficient stock for {product.name}. Only {product.stock} left.",
                        )
                        return redirect("cart:view")

                coupon = cart.coupon
                discount = coupon.calculate_discount(cart.subtotal) if coupon else cart.discount_amount
                order = Order.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    email=form.cleaned_data["email"].lower(),
                    full_name=form.cleaned_data["full_name"],
                    phone=form.cleaned_data["phone"],
                    shipping_line1=form.cleaned_data["shipping_line1"],
                    shipping_line2=form.cleaned_data["shipping_line2"],
                    shipping_city=form.cleaned_data["shipping_city"],
                    shipping_state=form.cleaned_data["shipping_state"],
                    shipping_postal_code=form.cleaned_data["shipping_postal_code"],
                    shipping_country=form.cleaned_data["shipping_country"],
                    coupon=coupon,
                    coupon_code=coupon.code if coupon else "",
                    subtotal=cart.subtotal,
                    discount_amount=discount,
                    shipping_amount=cart.shipping_amount,
                    tax_amount=cart.tax_amount,
                    total_amount=cart.grand_total,
                    payment_method=form.cleaned_data["payment_method"],
                    payment_status="cod" if form.cleaned_data["payment_method"] == "cod" else "pending",
                    status="confirmed" if form.cleaned_data["payment_method"] == "cod" else "pending",
                    notes=form.cleaned_data["notes"],
                    estimated_delivery=(timezone.now() + timedelta(days=5)).date(),
                )
                order.tracking_number = f"OPVTRK{order.id:06d}"
                order.save(update_fields=["tracking_number"])

                for item in items:
                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        product_name=item.product.name,
                        product_sku=item.product.sku,
                        selected_finish=item.selected_finish,
                        unit_price=item.product.price,
                        quantity=item.quantity,
                        line_total=item.line_total,
                    )
                    Product.objects.filter(pk=item.product_id).update(
                        stock=F("stock") - item.quantity,
                        sold_count=F("sold_count") + item.quantity,
                    )

                if coupon:
                    Coupon.objects.filter(pk=coupon.pk).update(used_count=F("used_count") + 1)

                # Clear cart
                cart.items.all().delete()
                cart.coupon = None
                cart.save(update_fields=["coupon"])

                if order.payment_method == "cod":
                    Payment.objects.create(
                        order=order,
                        user=order.user,
                        provider="cod",
                        amount=order.total_amount,
                        currency="INR",
                        status="cod_pending",
                    )
                    SiteAnalytics.objects.create(
                        event_type="purchase",
                        path=request.path,
                        user=order.user,
                        metadata={"order_number": order.order_number, "method": "cod", "amount": float(order.total_amount)},
                    )
                    log_user_activity(
                        "order_placed",
                        user_id=order.user_id,
                        metadata={"source": "web", "order_number": order.order_number, "payment_method": "cod", "amount": float(order.total_amount)},
                        dedupe_key=f"order_placed:{order.order_number}",
                        non_blocking=True,
                    )
                    log_analytics_event(
                        "purchase",
                        path=request.path,
                        user_id=order.user_id,
                        metadata={"source": "web", "order_number": order.order_number, "method": "cod", "amount": float(order.total_amount)},
                        dedupe_key=f"purchase:{order.order_number}",
                        non_blocking=True,
                    )
                    messages.success(
                        request,
                        f"Order {order.order_number} confirmed with Cash on Delivery!",
                    )
                    return redirect("orders:confirmation", order_number=order.order_number)

                # Redirect to Razorpay payment flow
                return redirect("payments:razorpay_checkout", order_number=order.order_number)
    else:
        initial = {}
        if request.user.is_authenticated:
            initial["email"] = request.user.email
            initial["full_name"] = request.user.get_full_name() or request.user.username
            if hasattr(request.user, "profile") and request.user.profile.phone:
                initial["phone"] = request.user.profile.phone
        if default_addr:
            initial.update(
                {
                    "full_name": default_addr.full_name,
                    "phone": default_addr.phone,
                    "shipping_line1": default_addr.line1,
                    "shipping_line2": default_addr.line2,
                    "shipping_city": default_addr.city,
                    "shipping_state": default_addr.state,
                    "shipping_postal_code": default_addr.postal_code,
                    "shipping_country": default_addr.country,
                }
            )
        form = CheckoutForm(initial=initial)

    return render(
        request,
        "orders/checkout.html",
        {"form": form, "cart": cart, "items": items, "saved_addresses": saved_addresses},
    )


def order_confirmation(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related("items", "payments"), order_number=order_number)
    return render(request, "orders/confirmation.html", {"order": order})


def order_tracking(request):
    order_number = request.GET.get("order_number", "").strip().upper()
    email = request.GET.get("email", "").strip().lower()
    order = None
    searched = False
    if order_number:
        searched = True
        qs = Order.objects.prefetch_related("items", "payments")
        if email:
            order = qs.filter(order_number__iexact=order_number, email__iexact=email).first()
        elif request.user.is_authenticated:
            if request.user.is_staff:
                order = qs.filter(order_number__iexact=order_number).first()
            else:
                order = qs.filter(order_number__iexact=order_number, user=request.user).first()
        else:
            order = qs.filter(order_number__iexact=order_number).first()
    return render(
        request,
        "orders/tracking.html",
        {"order": order, "searched": searched, "order_number": order_number, "email": email},
    )


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items", "payments")
    return render(request, "orders/history.html", {"orders": orders})


@login_required
def order_invoice(request, order_number):
    qs = Order.objects.prefetch_related("items", "payments")
    if request.user.is_staff:
        order = get_object_or_404(qs, order_number=order_number)
    else:
        order = get_object_or_404(qs, order_number=order_number, user=request.user)
    return render(request, "orders/invoice.html", {"order": order})
