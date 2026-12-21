from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.analytics.models import SiteAnalytics
from apps.cart.models import Wishlist
from apps.core.mongo_store import log_analytics_event, log_user_activity
from apps.orders.models import OrderItem

from .forms import ReviewForm
from .models import Category, Product, Review


def product_list(request):
    qs = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("images", "models_3d")
        .annotate(avg_rating=Avg("reviews__rating"))
    )

    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    in_stock = request.GET.get("in_stock", "").strip()
    has_3d = request.GET.get("has_3d", "").strip()
    badge = request.GET.get("badge", "").strip()
    sort = request.GET.get("sort", "featured").strip()

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(tagline__icontains=q)
            | Q(short_description__icontains=q)
            | Q(description__icontains=q)
            | Q(sku__icontains=q)
            | Q(category__name__icontains=q)
        )
        SiteAnalytics.objects.create(event_type="search", path=request.path, metadata={"query": q})
        log_analytics_event(
            "search",
            path=request.path,
            user_id=request.user.id if request.user.is_authenticated else None,
            metadata={"source": "web", "query": q[:100]},
            non_blocking=True,
        )

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug, is_active=True).first()
        if active_category:
            qs = qs.filter(category=active_category)

    if min_price:
        try:
            qs = qs.filter(price__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            qs = qs.filter(price__lte=float(max_price))
        except ValueError:
            pass
    if in_stock == "1":
        qs = qs.filter(stock__gt=0)
    if has_3d == "1":
        qs = qs.filter(models_3d__is_active=True).distinct()
    if badge:
        qs = qs.filter(badge=badge)

    sort_map = {
        "featured": ["-is_featured", "-sold_count", "-created_at"],
        "price_asc": ["price"],
        "price_desc": ["-price"],
        "newest": ["-created_at"],
        "popular": ["-sold_count", "-views_count"],
        "rating": ["-avg_rating", "-sold_count"],
    }
    qs = qs.order_by(*sort_map.get(sort, sort_map["featured"]))

    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    categories = Category.objects.filter(is_active=True).annotate(
        active_count=Count("products", filter=Q(products__is_active=True))
    )
    wishlist_ids = set()
    if request.user.is_authenticated:
        wishlist_ids = set(Wishlist.objects.filter(user=request.user).values_list("product_id", flat=True))

    return render(
        request,
        "products/list.html",
        {
            "page_obj": page_obj,
            "products": page_obj.object_list,
            "categories": categories,
            "active_category": active_category,
            "wishlist_ids": wishlist_ids,
            "filters": {
                "q": q,
                "category": category_slug,
                "min_price": min_price,
                "max_price": max_price,
                "in_stock": in_stock,
                "has_3d": has_3d,
                "badge": badge,
                "sort": sort,
            },
            "compare_ids": request.session.get("compare_ids", []),
        },
    )


def categories_view(request):
    categories = Category.objects.filter(is_active=True).annotate(
        active_count=Count("products", filter=Q(products__is_active=True))
    )
    return render(request, "products/categories.html", {"categories": categories})


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related(
            "images", "videos", "models_3d", "frames_360"
        ),
        slug=slug,
        is_active=True,
    )
    Product.objects.filter(pk=product.pk).update(views_count=F("views_count") + 1)
    user_obj = request.user if request.user.is_authenticated else None
    SiteAnalytics.objects.create(
        event_type="product_view",
        path=request.path,
        user=user_obj,
        metadata={"product_id": product.pk, "product_name": product.name},
    )
    log_analytics_event(
        "product_view",
        path=request.path,
        user_id=user_obj.id if user_obj else None,
        metadata={"source": "web", "product_id": product.pk, "product_slug": product.slug},
        non_blocking=True,
    )

    reviews = product.reviews.filter(is_approved=True).select_related("user")
    user_review = None
    in_wishlist = False
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        in_wishlist = Wishlist.objects.filter(user=request.user, product=product).exists()

    review_form = ReviewForm(instance=user_review)
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .prefetch_related("images")[:4]
    )
    frames_360_urls = [frame.image.url for frame in product.frames_360.all()]
    primary_model = product.primary_3d_model

    return render(
        request,
        "products/detail.html",
        {
            "product": product,
            "reviews": reviews,
            "review_form": review_form,
            "user_review": user_review,
            "in_wishlist": in_wishlist,
            "related_products": related_products,
            "primary_model": primary_model,
            "frames_360_urls": frames_360_urls,
            "rating_breakdown": [
                (star, reviews.filter(rating=star).count()) for star in (5, 4, 3, 2, 1)
            ],
        },
    )


@login_required
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if request.method == "POST":
        existing = Review.objects.filter(product=product, user=request.user).first()
        form = ReviewForm(request.POST, instance=existing)
        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.is_verified_purchase = OrderItem.objects.filter(
                order__user=request.user,
                product=product,
                order__status__in=["confirmed", "processing", "shipped", "out_for_delivery", "delivered"],
            ).exists()
            review.save()
            log_user_activity(
                "review_submitted",
                user_id=request.user.id,
                metadata={
                    "source": "web",
                    "product_id": product.pk,
                    "rating": review.rating,
                    "verified_purchase": review.is_verified_purchase,
                },
                dedupe_key=f"review:{review.pk}:{review.rating}",
                non_blocking=True,
            )
            messages.success(request, "Thank you! Your review has been published.")
        else:
            messages.error(request, "Please check your review fields and try again.")
    return redirect("products:detail", slug=product.slug)


def compare_products(request):
    ids_param = request.GET.get("ids", "")
    if ids_param:
        compare_ids = [int(i) for i in ids_param.split(",") if i.strip().isdigit()][:4]
        request.session["compare_ids"] = compare_ids
    else:
        compare_ids = request.session.get("compare_ids", [])

    products = list(
        Product.objects.filter(id__in=compare_ids, is_active=True)
        .select_related("category")
        .prefetch_related("images")
    )
    spec_keys = []
    for p in products:
        if isinstance(p.specifications, dict):
            for k in p.specifications.keys():
                if k not in spec_keys:
                    spec_keys.append(k)
    all_products = Product.objects.filter(is_active=True).only("id", "name", "slug")
    return render(
        request,
        "products/compare.html",
        {"products": products, "spec_keys": spec_keys, "all_products": all_products},
    )


def toggle_compare(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    compare_ids = list(request.session.get("compare_ids", []))
    if product.id in compare_ids:
        compare_ids.remove(product.id)
        messages.info(request, f"Removed {product.name} from comparison.")
    elif len(compare_ids) >= 4:
        messages.warning(request, "You can compare up to 4 OPTIVA devices at a time.")
    else:
        compare_ids.append(product.id)
        messages.success(request, f"Added {product.name} to comparison.")
    request.session["compare_ids"] = compare_ids
    return redirect(request.META.get("HTTP_REFERER", "products:compare"))
