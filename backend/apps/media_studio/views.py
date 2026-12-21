import json
import os

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import HeroBanner
from apps.core.validators import (
    staff_required,
    validate_image_file,
    validate_model_file,
    validate_video_file,
)
from apps.products.models import Product, Product3DModel, ProductFrame360, ProductImage, ProductVideo


@staff_required
def studio_home(request):
    products = Product.objects.select_related("category").prefetch_related(
        "images", "videos", "models_3d", "frames_360"
    )
    banners = HeroBanner.objects.all()
    if request.method == "POST" and request.POST.get("action") == "upload_banner":
        try:
            image = request.FILES.get("image")
            video = request.FILES.get("video")
            if image:
                validate_image_file(image)
            if video:
                validate_video_file(video)
            HeroBanner.objects.create(
                title=request.POST.get("title", "OPTIVA Showcase").strip(),
                eyebrow=request.POST.get("eyebrow", "OPTIVA TECHNOLOGIES").strip(),
                subtitle=request.POST.get("subtitle", "").strip(),
                placement=request.POST.get("placement", "home_hero"),
                cta_text=request.POST.get("cta_text", "Explore OPTIVA").strip(),
                cta_url=request.POST.get("cta_url", "/products/").strip(),
                image=image,
                video=video,
                is_active=True,
            )
            messages.success(request, "Website banner / hero video uploaded successfully.")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        return redirect("media_studio:home")

    return render(
        request,
        "media_studio/studio.html",
        {
            "products": products,
            "banners": banners,
            "placement_choices": HeroBanner.PLACEMENT_CHOICES,
            "total_images": ProductImage.objects.count(),
            "total_videos": ProductVideo.objects.count(),
            "total_models": Product3DModel.objects.count(),
            "total_frames": ProductFrame360.objects.count(),
        },
    )


@staff_required
@require_POST
def delete_banner(request, banner_id):
    banner = get_object_or_404(HeroBanner, pk=banner_id)
    banner.delete()
    messages.info(request, "Banner removed.")
    return redirect("media_studio:home")


@staff_required
def product_media(request, product_id):
    product = get_object_or_404(
        Product.objects.prefetch_related("images", "videos", "models_3d", "frames_360"),
        pk=product_id,
    )

    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "upload_images":
                files = request.FILES.getlist("images")
                for idx, f in enumerate(files):
                    validate_image_file(f)
                    is_primary = (idx == 0 and not product.images.filter(is_primary=True).exists())
                    ProductImage.objects.create(
                        product=product,
                        image=f,
                        alt_text=request.POST.get("alt_text", product.name).strip(),
                        is_primary=is_primary,
                        display_order=product.images.count(),
                    )
                messages.success(request, f"Uploaded {len(files)} product image(s).")

            elif action == "upload_video":
                vid = request.FILES.get("video_file")
                poster = request.FILES.get("poster_image")
                ext_url = request.POST.get("external_url", "").strip()
                if vid:
                    validate_video_file(vid)
                if poster:
                    validate_image_file(poster)
                if not vid and not ext_url:
                    raise ValidationError("Please upload a video file or provide an external video URL.")
                ProductVideo.objects.create(
                    product=product,
                    title=request.POST.get("title", f"{product.name} Demo").strip(),
                    video_file=vid,
                    external_url=ext_url,
                    poster_image=poster,
                    is_featured=bool(request.POST.get("is_featured")),
                )
                messages.success(request, "Product demonstration video uploaded.")

            elif action == "upload_3d_model":
                model_file = request.FILES.get("model_file")
                poster = request.FILES.get("poster_image")
                if not model_file:
                    raise ValidationError("Please choose a .glb or .gltf 3D model file.")
                validate_model_file(model_file)
                if poster:
                    validate_image_file(poster)
                ext = os.path.splitext(model_file.name)[1].lower().lstrip(".")
                raw_hotspots = request.POST.get("hotspots", "").strip()
                hotspots = []
                if raw_hotspots:
                    try:
                        parsed = json.loads(raw_hotspots)
                        if isinstance(parsed, list):
                            hotspots = parsed
                    except json.JSONDecodeError:
                        raise ValidationError("Hotspots must be valid JSON array.")
                Product3DModel.objects.create(
                    product=product,
                    title=request.POST.get("title", f"{product.name} 3D").strip(),
                    model_file=model_file,
                    file_format="gltf" if ext == "gltf" else "glb",
                    poster_image=poster,
                    hotspots=hotspots,
                    is_active=True,
                )
                messages.success(request, "Interactive 3D model uploaded and activated.")

            elif action == "upload_frames_360":
                files = sorted(request.FILES.getlist("frames"), key=lambda f: f.name)
                start_idx = product.frames_360.count()
                for offset, f in enumerate(files):
                    validate_image_file(f)
                    ProductFrame360.objects.create(
                        product=product, image=f, frame_index=start_idx + offset
                    )
                messages.success(request, f"Uploaded {len(files)} frame(s) to 360° sequence.")

        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        return redirect("media_studio:product_media", product_id=product.id)

    return render(request, "media_studio/product_media.html", {"product": product})


@staff_required
@require_POST
def set_primary_image(request, image_id):
    img = get_object_or_404(ProductImage, pk=image_id)
    img.is_primary = True
    img.save()
    messages.success(request, "Primary product image updated.")
    return redirect("media_studio:product_media", product_id=img.product_id)


@staff_required
@require_POST
def delete_image(request, image_id):
    img = get_object_or_404(ProductImage, pk=image_id)
    pid = img.product_id
    img.delete()
    messages.info(request, "Image deleted.")
    return redirect("media_studio:product_media", product_id=pid)


@staff_required
@require_POST
def delete_video(request, video_id):
    vid = get_object_or_404(ProductVideo, pk=video_id)
    pid = vid.product_id
    vid.delete()
    messages.info(request, "Video deleted.")
    return redirect("media_studio:product_media", product_id=pid)


@staff_required
@require_POST
def delete_3d_model(request, model_id):
    mdl = get_object_or_404(Product3DModel, pk=model_id)
    pid = mdl.product_id
    mdl.delete()
    messages.info(request, "3D model deleted.")
    return redirect("media_studio:product_media", product_id=pid)


@staff_required
@require_POST
def clear_frames_360(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    product.frames_360.all().delete()
    messages.info(request, "360° image sequence cleared.")
    return redirect("media_studio:product_media", product_id=product.id)
