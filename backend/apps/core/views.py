from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.products.models import Category, Product

from .forms import ContactForm
from .management.commands.ensure_catalog import ensure_public_catalog_loaded
from .models import HeroBanner, Newsletter, SiteSetting, Testimonial


def home(request):
    ensure_public_catalog_loaded()
    settings_obj = SiteSetting.get_solo()
    hero_banner = HeroBanner.objects.filter(placement="home_hero", is_active=True).first()
    hero_video_url = (
        hero_banner.video.url
        if (hero_banner and hero_banner.video)
        else "/media/banners/videos/optiva_brand_film.mp4"
    )
    showcase_banners = HeroBanner.objects.filter(placement="home_showcase", is_active=True)[:3]
    featured_products = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related("category")
        .prefetch_related("images", "models_3d")[:6]
    )
    new_arrivals = (
        Product.objects.filter(is_active=True, is_new_arrival=True)
        .select_related("category")
        .prefetch_related("images")[:4]
    )
    flagship = featured_products[0] if featured_products else Product.objects.filter(is_active=True).first()
    categories = Category.objects.filter(is_active=True)[:6]
    testimonials = Testimonial.objects.filter(is_featured=True)[:4]
    return render(
        request,
        "core/home.html",
        {
            "settings_obj": settings_obj,
            "hero_banner": hero_banner,
            "hero_video_url": hero_video_url,
            "showcase_banners": showcase_banners,
            "featured_products": featured_products,
            "new_arrivals": new_arrivals,
            "flagship": flagship,
            "categories": categories,
            "testimonials": testimonials,
        },
    )


def explore(request):
    products = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images")[:8]
    categories = Category.objects.filter(is_active=True)
    return render(request, "core/explore.html", {"products": products, "categories": categories})


def technology(request):
    banner = HeroBanner.objects.filter(placement="technology_banner", is_active=True).first()
    flagship = Product.objects.filter(is_active=True, is_featured=True).first()
    return render(request, "core/technology.html", {"banner": banner, "flagship": flagship})


def innovation(request):
    settings_obj = SiteSetting.get_solo()
    products = Product.objects.filter(is_active=True).order_by("-sold_count")[:4]
    return render(request, "core/innovation.html", {"settings_obj": settings_obj, "products": products})


def experience(request):
    banner = HeroBanner.objects.filter(placement="experience_banner", is_active=True).first()
    products_3d = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("models_3d", "images")[:8]
    )
    selected_slug = request.GET.get("product")
    active_product = None
    if selected_slug:
        active_product = products_3d.filter(slug=selected_slug).first()
    if not active_product and products_3d:
        active_product = products_3d[0]
    return render(
        request,
        "core/experience.html",
        {"banner": banner, "products_3d": products_3d, "active_product": active_product},
    )


def about(request):
    return render(request, "core/about.html", {"settings_obj": SiteSetting.get_solo()})


def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you for contacting OPTIVA. Our concierge team will respond shortly.")
            return redirect("core:contact")
    else:
        form = ContactForm()
    return render(request, "core/contact.html", {"form": form, "settings_obj": SiteSetting.get_solo()})


@require_POST
def newsletter_subscribe(request):
    email = request.POST.get("email", "").strip().lower()
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", "")
    if not email or "@" not in email:
        if is_ajax:
            return JsonResponse({"ok": False, "message": "Please enter a valid email address."}, status=400)
        messages.error(request, "Please enter a valid email address.")
        return redirect(request.META.get("HTTP_REFERER", "core:home"))

    obj, created = Newsletter.objects.get_or_create(email=email, defaults={"is_active": True})
    if not created and not obj.is_active:
        obj.is_active = True
        obj.save(update_fields=["is_active"])
        msg = "Welcome back! Your OPTIVA newsletter subscription is active again."
    elif created:
        msg = "You're subscribed to OPTIVA launches, spatial labs, and exclusive offers."
    else:
        msg = "This email is already subscribed to OPTIVA dispatches."

    if is_ajax:
        return JsonResponse({"ok": True, "message": msg})
    messages.success(request, msg)
    return redirect(request.META.get("HTTP_REFERER", "core:home"))


def privacy(request):
    return render(request, "core/privacy.html")


def terms(request):
    return render(request, "core/terms.html")
