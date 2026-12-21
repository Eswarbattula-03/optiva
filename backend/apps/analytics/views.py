import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.cart.models import Coupon
from apps.core.models import ContactMessage, HeroBanner, Newsletter, SiteSetting, Testimonial
from apps.core.validators import staff_required
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.products.forms import CategoryForm, ProductForm
from apps.products.models import Category, Product

from .models import SiteAnalytics


def _revenue_series(months: int = 6):
    start = timezone.now() - timedelta(days=30 * months)
    qs = (
        Order.objects.filter(created_at__gte=start)
        .exclude(status__in=["cancelled", "refunded"])
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(revenue=Sum("total_amount"), orders=Count("id"))
        .order_by("month")
    )
    labels = []
    revenues = []
    counts = []
    for row in qs:
        labels.append(row["month"].strftime("%b %Y") if row["month"] else "")
        revenues.append(float(row["revenue"] or 0))
        counts.append(row["orders"])
    if not labels:
        labels = [timezone.now().strftime("%b %Y")]
        revenues = [0.0]
        counts = [0]
    return labels, revenues, counts


@staff_required
def admin_dashboard(request):
    valid_orders = Order.objects.exclude(status__in=["cancelled", "refunded"])
    total_revenue = valid_orders.aggregate(total=Sum("total_amount"))["total"] or 0
    total_orders = Order.objects.count()
    total_customers = User.objects.filter(is_staff=False).count()
    total_products = Product.objects.count()
    low_stock_products = Product.objects.filter(stock__lte=F("low_stock_threshold"), is_active=True)[:6]
    best_sellers = Product.objects.order_by("-sold_count", "-views_count")[:5]
    recent_orders = Order.objects.all()[:8]
    unread_messages = ContactMessage.objects.filter(status="new").count()

    labels, revenues, counts = _revenue_series(6)
    status_breakdown = list(
        Order.objects.values("status").annotate(count=Count("id")).order_by("-count")
    )
    category_sales = list(
        Category.objects.annotate(total_sold=Sum("products__sold_count")).values("name", "total_sold")
    )

    return render(
        request,
        "analytics/admin_dashboard.html",
        {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_customers": total_customers,
            "total_products": total_products,
            "low_stock_products": low_stock_products,
            "best_sellers": best_sellers,
            "recent_orders": recent_orders,
            "unread_messages": unread_messages,
            "chart_labels_json": json.dumps(labels),
            "chart_revenue_json": json.dumps(revenues),
            "chart_orders_json": json.dumps(counts),
            "cat_labels_json": json.dumps([c["name"] for c in category_sales]),
            "cat_values_json": json.dumps([c["total_sold"] or 0 for c in category_sales]),
            "status_breakdown": status_breakdown,
        },
    )


@staff_required
def analytics_dashboard(request):
    since_30 = timezone.now() - timedelta(days=30)
    events_30 = SiteAnalytics.objects.filter(created_at__gte=since_30)
    page_views = events_30.filter(event_type="page_view").count()
    product_views = events_30.filter(event_type="product_view").count()
    add_to_carts = events_30.filter(event_type="add_to_cart").count()
    purchases = events_30.filter(event_type="purchase").count()
    ai_queries = events_30.filter(event_type="ai_query").count()
    searches = events_30.filter(event_type="search").count()

    devices = list(events_30.values("device_type").annotate(count=Count("id")))
    top_pages = list(
        events_30.filter(event_type="page_view")
        .values("path")
        .annotate(views=Count("id"))
        .order_by("-views")[:8]
    )
    newsletter_count = Newsletter.objects.filter(is_active=True).count()
    conversion_rate = round((purchases / product_views) * 100, 1) if product_views else 0.0
    labels, revenues, counts = _revenue_series(6)

    return render(
        request,
        "analytics/analytics_dashboard.html",
        {
            "page_views": page_views,
            "product_views": product_views,
            "add_to_carts": add_to_carts,
            "purchases": purchases,
            "ai_queries": ai_queries,
            "searches": searches,
            "newsletter_count": newsletter_count,
            "conversion_rate": conversion_rate,
            "top_pages": top_pages,
            "device_labels_json": json.dumps([d["device_type"].title() for d in devices] or ["Desktop"]),
            "device_values_json": json.dumps([d["count"] for d in devices] or [0]),
            "funnel_json": json.dumps([page_views, product_views, add_to_carts, purchases]),
            "chart_labels_json": json.dumps(labels),
            "chart_revenue_json": json.dumps(revenues),
        },
    )


@staff_required
def manage_products(request):
    q = request.GET.get("q", "").strip()
    products = Product.objects.select_related("category").prefetch_related("images")
    if q:
        products = products.filter(Q(name__icontains=q) | Q(sku__icontains=q))
    return render(request, "analytics/manage_products.html", {"products": products, "q": q})


@staff_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"Created product '{product.name}'. Upload images/3D models in Media Studio.")
            return redirect("media_studio:product_media", product_id=product.id)
    else:
        form = ProductForm()
    return render(request, "analytics/product_form.html", {"form": form, "mode": "Create"})


@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated '{product.name}'.")
            return redirect("analytics:manage_products")
    else:
        form = ProductForm(instance=product)
    return render(request, "analytics/product_form.html", {"form": form, "product": product, "mode": "Edit"})


@staff_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    messages.info(request, f"Deleted product '{name}'.")
    return redirect("analytics:manage_products")


@staff_required
def manage_categories(request):
    categories = Category.objects.annotate(product_count=Count("products"))
    if request.method == "POST":
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created.")
            return redirect("analytics:manage_categories")
    else:
        form = CategoryForm()
    return render(request, "analytics/manage_categories.html", {"categories": categories, "form": form})


@staff_required
@require_POST
def category_delete(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if cat.products.exists():
        messages.error(request, "Cannot delete a category that still contains products.")
    else:
        cat.delete()
        messages.info(request, "Category deleted.")
    return redirect("analytics:manage_categories")


@staff_required
def manage_orders(request):
    status_filter = request.GET.get("status", "").strip()
    orders = Order.objects.prefetch_related("items")
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(
        request,
        "analytics/manage_orders.html",
        {"orders": orders, "status_filter": status_filter, "status_choices": Order.STATUS_CHOICES},
    )


@staff_required
@require_POST
def update_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get("status", "").strip()
    valid_statuses = dict(Order.STATUS_CHOICES)
    if new_status in valid_statuses:
        order.status = new_status
        tracking = request.POST.get("tracking_number", "").strip()
        if tracking:
            order.tracking_number = tracking
        order.save(update_fields=["status", "tracking_number"])
        messages.success(request, f"Order {order.order_number} updated to {valid_statuses[new_status]}.")
    return redirect("analytics:manage_orders")


@staff_required
def manage_customers(request):
    customers = (
        User.objects.select_related("profile")
        .annotate(order_count=Count("orders"), total_spent=Sum("orders__total_amount"))
        .order_by("-date_joined")
    )
    return render(request, "analytics/manage_customers.html", {"customers": customers})


@staff_required
def manage_payments(request):
    payments = Payment.objects.select_related("order", "user").prefetch_related("refunds")
    return render(request, "analytics/manage_payments.html", {"payments": payments})


@staff_required
def manage_coupons(request):
    if request.method == "POST":
        code = request.POST.get("code", "").strip().upper()
        discount_type = request.POST.get("discount_type", "percent")
        discount_value = request.POST.get("discount_value", "10")
        min_order = request.POST.get("min_order_amount", "0") or "0"
        desc = request.POST.get("description", "").strip()
        if code:
            Coupon.objects.update_or_create(
                code=code,
                defaults={
                    "description": desc,
                    "discount_type": discount_type,
                    "discount_value": discount_value,
                    "min_order_amount": min_order,
                    "is_active": True,
                },
            )
            messages.success(request, f"Coupon {code} saved.")
        return redirect("analytics:manage_coupons")
    coupons = Coupon.objects.all()
    return render(request, "analytics/manage_coupons.html", {"coupons": coupons})


@staff_required
@require_POST
def toggle_coupon(request, pk):
    coupon = get_object_or_404(Coupon, pk=pk)
    coupon.is_active = not coupon.is_active
    coupon.save(update_fields=["is_active"])
    messages.info(request, f"Coupon {coupon.code} {'activated' if coupon.is_active else 'paused'}.")
    return redirect("analytics:manage_coupons")


@staff_required
def manage_content(request):
    settings_obj = SiteSetting.get_solo()
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "settings":
            for field in (
                "site_name", "tagline", "announcement_text", "hero_headline",
                "hero_subheadline", "innovation_headline", "innovation_body",
                "support_email", "support_phone", "headquarters",
            ):
                if field in request.POST:
                    setattr(settings_obj, field, request.POST.get(field, "").strip())
            settings_obj.save()
            messages.success(request, "Homepage content updated.")
        elif action == "testimonial":
            Testimonial.objects.create(
                author_name=request.POST.get("author_name", "").strip(),
                author_role=request.POST.get("author_role", "").strip(),
                quote=request.POST.get("quote", "").strip(),
                rating=int(request.POST.get("rating", 5)),
                product_name=request.POST.get("product_name", "").strip(),
                is_featured=True,
            )
            messages.success(request, "Customer testimonial added.")
        elif action == "resolve_message":
            msg_id = request.POST.get("message_id")
            ContactMessage.objects.filter(pk=msg_id).update(status="resolved")
            messages.success(request, "Message marked as resolved.")
        return redirect("analytics:manage_content")

    banners = HeroBanner.objects.all()
    testimonials = Testimonial.objects.all()
    contact_messages = ContactMessage.objects.all()[:20]
    subscribers = Newsletter.objects.all()[:30]
    return render(
        request,
        "analytics/manage_content.html",
        {
            "settings_obj": settings_obj,
            "banners": banners,
            "testimonials": testimonials,
            "contact_messages": contact_messages,
            "subscribers": subscribers,
        },
    )
