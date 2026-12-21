"""Secure upload validators and role-based access control helpers."""
import os
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.shortcuts import redirect

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov"}
ALLOWED_MODEL_EXTENSIONS = {".glb", ".gltf"}


def _check_ext_and_size(file_obj, allowed_exts: set[str], max_mb: int, label: str):
    if not file_obj:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in allowed_exts:
        allowed_str = ", ".join(sorted(allowed_exts))
        raise ValidationError(f"Invalid {label} format '{ext}'. Allowed formats: {allowed_str}.")
    max_bytes = max_mb * 1024 * 1024
    if file_obj.size > max_bytes:
        raise ValidationError(f"{label.capitalize()} file exceeds the maximum allowed size of {max_mb} MB.")


def validate_image_file(file_obj):
    _check_ext_and_size(
        file_obj, ALLOWED_IMAGE_EXTENSIONS, getattr(settings, "OPTIVA_MAX_IMAGE_MB", 10), "image"
    )


def validate_video_file(file_obj):
    _check_ext_and_size(
        file_obj, ALLOWED_VIDEO_EXTENSIONS, getattr(settings, "OPTIVA_MAX_VIDEO_MB", 100), "video"
    )


def validate_model_file(file_obj):
    _check_ext_and_size(
        file_obj, ALLOWED_MODEL_EXTENSIONS, getattr(settings, "OPTIVA_MAX_MODEL_MB", 50), "3D model"
    )


def staff_required(view_func):
    """Role-based access control decorator allowing only authenticated staff/superusers."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url=settings.LOGIN_URL)
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "You do not have permission to access the OPTIVA Control Center.")
            return redirect("core:home")
        return view_func(request, *args, **kwargs)

    return wrapper


def format_inr(amount) -> str:
    """Format a numeric amount as Indian Rupee string (e.g. ₹1,49,900)."""
    try:
        value = int(round(float(amount)))
    except (TypeError, ValueError):
        return "₹0"
    negative = value < 0
    s = str(abs(value))
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        formatted = ",".join(parts) + "," + last3
    return f"{'-' if negative else ''}₹{formatted}"
