import json
import os
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.models import HeroBanner
from apps.products.models import Product, ProductVideo

from .models import AppPreference, CloudFile, MeetingRoom, OptivaDevice, WorkspaceWindow

ALLOWED_CLOUD_EXTENSIONS = {
    ".pdf", ".txt", ".md", ".csv", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg",
    ".mp4", ".webm", ".mov", ".mp3", ".wav",
    ".glb", ".gltf", ".zip", ".json",
}
MAX_CLOUD_FILE_MB = 50
CLOUD_QUOTA_BYTES = 5 * 1024 * 1024 * 1024  # 5 GB virtual quota


def _seed_user_os(user):
    """Provision starter devices, spatial windows & meeting room once for a user."""
    prefs, _ = AppPreference.objects.get_or_create(user=user)
    if not OptivaDevice.objects.filter(user=user).exists():
        suffix = f"{user.id:03d}"
        OptivaDevice.objects.create(
            user=user, name="OPTIVA Vision One Pro", device_type="headset",
            serial_number=f"OPV-V1P-{suffix}-A1", firmware_version="2.4.1",
            battery_level=92, signal_strength=98, status="connected", calibrated=True,
        )
        OptivaDevice.objects.create(
            user=user, name="OPTIVA Lens Aero", device_type="glasses",
            serial_number=f"OPV-LA-{suffix}-B2", firmware_version="1.9.4",
            battery_level=78, signal_strength=94, status="standby", calibrated=True,
        )
        OptivaDevice.objects.create(
            user=user, name="OPTIVA Acoustic Pulse", device_type="audio",
            serial_number=f"OPV-AP-{suffix}-C3", firmware_version="2.1.0",
            battery_level=100, signal_strength=99, status="connected", calibrated=True,
        )
    if not WorkspaceWindow.objects.filter(user=user).exists():
        WorkspaceWindow.objects.create(
            user=user, title="Executive Brief", window_type="note",
            content="Review Q4 optical yield targets.\nPrepare spatial keynote demo.\nSync Lens Aero firmware.",
            pos_x=48, pos_y=56, pos_z=20, width=290,
        )
        WorkspaceWindow.objects.create(
            user=user, title="Vision One Telemetry", window_type="telemetry",
            content="Connected over Wi-Fi 7 • 11 ms photon pipeline",
            pos_x=380, pos_y=48, pos_z=45, width=270,
        )
        WorkspaceWindow.objects.create(
            user=user, title="Today's Focus", window_type="checklist",
            content="Approve industrial finish samples\nHost design sync in Studio Room\nReview cinema color grade",
            pos_x=210, pos_y=280, pos_z=15, width=300,
        )
    if not MeetingRoom.objects.filter(host=user).exists():
        MeetingRoom.objects.create(
            host=user,
            title="OPTIVA Spatial Design Review",
            description="Weekly hardware optics & finish review session.",
            scheduled_for=timezone.now(),
        )
    return prefs


def app_home(request):
    """OPTIVA OS Home Dashboard (authenticated users get live DB data; guests get clean preview)."""
    prefs = None
    devices = []
    recent_files = []
    upcoming_meetings = []
    storage_used = 0
    if request.user.is_authenticated:
        prefs = _seed_user_os(request.user)
        devices = list(OptivaDevice.objects.filter(user=request.user)[:4])
        recent_files = list(CloudFile.objects.filter(user=request.user)[:5])
        upcoming_meetings = list(MeetingRoom.objects.filter(host=request.user, is_active=True)[:3])
        storage_used = CloudFile.objects.filter(user=request.user).aggregate(total=Sum("file_size"))["total"] or 0

    hero_banner = HeroBanner.objects.filter(placement="home_hero", is_active=True).first()
    featured_products = Product.objects.filter(is_active=True, is_featured=True).prefetch_related("images")[:4]
    connected_count = sum(1 for d in devices if d.status == "connected")
    storage_pct = min(100, round((storage_used / CLOUD_QUOTA_BYTES) * 100, 1)) if storage_used else 0

    return render(
        request,
        "optiva_app/home.html",
        {
            "prefs": prefs,
            "devices": devices,
            "connected_count": connected_count,
            "recent_files": recent_files,
            "upcoming_meetings": upcoming_meetings,
            "hero_banner": hero_banner,
            "featured_products": featured_products,
            "storage_used_mb": round(storage_used / (1024 * 1024), 2),
            "storage_pct": storage_pct,
            "active_nav": "home",
        },
    )


@login_required
def devices_view(request):
    prefs = _seed_user_os(request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "pair":
            name = request.POST.get("name", "OPTIVA Vision Device").strip()
            dtype = request.POST.get("device_type", "headset")
            serial = f"OPV-{uuid.uuid4().hex[:6].upper()}"
            OptivaDevice.objects.create(
                user=request.user, name=name, device_type=dtype,
                serial_number=serial, status="connected", battery_level=100, signal_strength=98,
            )
            messages.success(request, f"Paired {name} ({serial}).")
        elif action == "toggle":
            dev = get_object_or_404(OptivaDevice, pk=request.POST.get("device_id"), user=request.user)
            dev.status = "standby" if dev.status == "connected" else "connected"
            dev.last_synced = timezone.now()
            dev.save(update_fields=["status", "last_synced"])
            messages.info(request, f"{dev.name} is now {dev.get_status_display()}.")
        elif action == "calibrate":
            dev = get_object_or_404(OptivaDevice, pk=request.POST.get("device_id"), user=request.user)
            dev.calibrated = True
            dev.last_synced = timezone.now()
            dev.save(update_fields=["calibrated", "last_synced"])
            messages.success(request, f"Optical calibration complete for {dev.name}.")
        elif action == "remove":
            dev = get_object_or_404(OptivaDevice, pk=request.POST.get("device_id"), user=request.user)
            dev.delete()
            messages.info(request, "Device unpaired.")
        return redirect("optiva_app:devices")

    devices = OptivaDevice.objects.filter(user=request.user)
    return render(
        request,
        "optiva_app/devices.html",
        {"prefs": prefs, "devices": devices, "device_types": OptivaDevice.DEVICE_TYPES, "active_nav": "devices"},
    )


@login_required
def workspace_view(request):
    prefs = _seed_user_os(request.user)
    windows = list(WorkspaceWindow.objects.filter(user=request.user))
    devices = OptivaDevice.objects.filter(user=request.user, status="connected")
    return render(
        request,
        "optiva_app/workspace.html",
        {
            "prefs": prefs,
            "windows": windows,
            "devices": devices,
            "env_choices": AppPreference.ENV_CHOICES,
            "active_nav": "workspace",
        },
    )


@login_required
@require_POST
def workspace_save_api(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except ValueError:
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    action = payload.get("action")
    if action == "move":
        win = get_object_or_404(WorkspaceWindow, pk=payload.get("id"), user=request.user)
        win.pos_x = max(0, min(1400, int(payload.get("x", win.pos_x))))
        win.pos_y = max(0, min(900, int(payload.get("y", win.pos_y))))
        win.save(update_fields=["pos_x", "pos_y"])
        return JsonResponse({"ok": True})

    if action == "create":
        title = str(payload.get("title", "Spatial Note")).strip()[:100] or "Spatial Note"
        wtype = payload.get("window_type", "note")
        content = str(payload.get("content", "")).strip()
        win = WorkspaceWindow.objects.create(
            user=request.user, title=title, window_type=wtype, content=content,
            pos_x=100 + (WorkspaceWindow.objects.filter(user=request.user).count() * 26) % 240,
            pos_y=80 + (WorkspaceWindow.objects.filter(user=request.user).count() * 22) % 180,
        )
        return JsonResponse({"ok": True, "id": win.id, "title": win.title, "content": win.content, "x": win.pos_x, "y": win.pos_y})

    if action == "update_content":
        win = get_object_or_404(WorkspaceWindow, pk=payload.get("id"), user=request.user)
        win.content = str(payload.get("content", ""))
        win.save(update_fields=["content"])
        return JsonResponse({"ok": True})

    if action == "delete":
        WorkspaceWindow.objects.filter(pk=payload.get("id"), user=request.user).delete()
        return JsonResponse({"ok": True})

    if action == "env":
        prefs, _ = AppPreference.objects.get_or_create(user=request.user)
        env = payload.get("environment", "obsidian")
        if env in dict(AppPreference.ENV_CHOICES):
            prefs.workspace_environment = env
            prefs.save(update_fields=["workspace_environment"])
        return JsonResponse({"ok": True})

    return JsonResponse({"ok": False, "error": "Unknown action"}, status=400)


def cinema_view(request):
    prefs = _seed_user_os(request.user) if request.user.is_authenticated else None
    hero_banner = HeroBanner.objects.filter(placement="home_hero", is_active=True).first()
    product_videos = ProductVideo.objects.select_related("product").all()[:8]
    return render(
        request,
        "optiva_app/cinema.html",
        {
            "prefs": prefs,
            "hero_banner": hero_banner,
            "product_videos": product_videos,
            "active_nav": "cinema",
        },
    )


def studio_3d_view(request):
    prefs = _seed_user_os(request.user) if request.user.is_authenticated else None
    products_3d = Product.objects.filter(is_active=True).prefetch_related("models_3d", "images")[:8]
    selected_slug = request.GET.get("product")
    active_product = products_3d.filter(slug=selected_slug).first() if selected_slug else None
    if not active_product and products_3d:
        active_product = products_3d[0]
    return render(
        request,
        "optiva_app/studio_3d.html",
        {
            "prefs": prefs,
            "products_3d": products_3d,
            "active_product": active_product,
            "active_nav": "studio3d",
        },
    )


@login_required
def cloud_view(request):
    prefs = _seed_user_os(request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "upload":
            f = request.FILES.get("file")
            if not f:
                messages.error(request, "Please select a file to upload.")
            else:
                ext = os.path.splitext(f.name)[1].lower()
                if ext not in ALLOWED_CLOUD_EXTENSIONS:
                    messages.error(request, f"File type '{ext}' is not permitted.")
                elif f.size > MAX_CLOUD_FILE_MB * 1024 * 1024:
                    messages.error(request, f"File exceeds the {MAX_CLOUD_FILE_MB} MB limit.")
                else:
                    title = request.POST.get("title", "").strip() or os.path.splitext(f.name)[0]
                    folder = request.POST.get("folder", "Documents")
                    CloudFile.objects.create(
                        user=request.user, title=title[:180], folder=folder,
                        file=f, file_size=f.size, file_ext=ext.lstrip(".").upper(),
                    )
                    messages.success(request, f"Uploaded '{title}' to OPTIVA Cloud.")
        elif action == "star":
            cf = get_object_or_404(CloudFile, pk=request.POST.get("file_id"), user=request.user)
            cf.is_starred = not cf.is_starred
            cf.save(update_fields=["is_starred"])
        elif action == "delete":
            cf = get_object_or_404(CloudFile, pk=request.POST.get("file_id"), user=request.user)
            cf.file.delete(save=False)
            cf.delete()
            messages.info(request, "File deleted from OPTIVA Cloud.")
        return redirect("optiva_app:cloud")

    folder = request.GET.get("folder", "").strip()
    q = request.GET.get("q", "").strip()
    files = CloudFile.objects.filter(user=request.user)
    if folder:
        files = files.filter(folder=folder)
    if q:
        files = files.filter(Q(title__icontains=q) | Q(file_ext__icontains=q))
    total_used = CloudFile.objects.filter(user=request.user).aggregate(total=Sum("file_size"))["total"] or 0
    return render(
        request,
        "optiva_app/cloud.html",
        {
            "prefs": prefs,
            "files": files,
            "folder": folder,
            "q": q,
            "folders": [f[0] for f in CloudFile.FOLDERS],
            "total_used_mb": round(total_used / (1024 * 1024), 2),
            "storage_pct": min(100, round((total_used / CLOUD_QUOTA_BYTES) * 100, 2)),
            "active_nav": "cloud",
        },
    )


@login_required
def cloud_download(request, file_id):
    cf = get_object_or_404(CloudFile, pk=file_id, user=request.user)
    if not cf.file or not os.path.isfile(cf.file.path):
        raise Http404("File missing from storage.")
    return FileResponse(open(cf.file.path, "rb"), as_attachment=True, filename=os.path.basename(cf.file.name))


@login_required
def meetings_view(request):
    prefs = _seed_user_os(request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create":
            title = request.POST.get("title", "OPTIVA Session").strip()[:160]
            desc = request.POST.get("description", "").strip()[:280]
            room = MeetingRoom.objects.create(host=request.user, title=title, description=desc)
            messages.success(request, f"Created meeting room '{room.title}' ({room.room_code}).")
            return redirect("optiva_app:meeting_room", room_code=room.room_code)
        elif action == "delete":
            MeetingRoom.objects.filter(pk=request.POST.get("room_id"), host=request.user).delete()
            messages.info(request, "Meeting removed.")
            return redirect("optiva_app:meetings")

    rooms = MeetingRoom.objects.filter(host=request.user)
    return render(
        request,
        "optiva_app/meetings.html",
        {"prefs": prefs, "rooms": rooms, "active_nav": "meetings"},
    )


@login_required
def meeting_room_view(request, room_code):
    prefs = _seed_user_os(request.user)
    room = get_object_or_404(MeetingRoom, room_code=room_code)
    return render(
        request,
        "optiva_app/meeting_room.html",
        {"prefs": prefs, "room": room, "active_nav": "meetings"},
    )


@login_required
def assistant_app_view(request):
    prefs = _seed_user_os(request.user)
    return render(request, "optiva_app/assistant.html", {"prefs": prefs, "active_nav": "assistant"})


@login_required
def settings_view(request):
    prefs = _seed_user_os(request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "profile":
            request.user.first_name = request.POST.get("first_name", "").strip()[:60]
            request.user.last_name = request.POST.get("last_name", "").strip()[:60]
            request.user.save(update_fields=["first_name", "last_name"])
            if hasattr(request.user, "profile"):
                request.user.profile.phone = request.POST.get("phone", "").strip()[:25]
                request.user.profile.save(update_fields=["phone"])
            messages.success(request, "Profile updated.")
        elif action == "prefs":
            theme = request.POST.get("theme", "dark")
            if theme in ("dark", "light"):
                prefs.theme = theme
            env = request.POST.get("workspace_environment", "obsidian")
            if env in dict(AppPreference.ENV_CHOICES):
                prefs.workspace_environment = env
            prefs.spatial_audio_enabled = bool(request.POST.get("spatial_audio_enabled"))
            prefs.notifications_enabled = bool(request.POST.get("notifications_enabled"))
            prefs.auto_connect_devices = bool(request.POST.get("auto_connect_devices"))
            prefs.save()
            messages.success(request, "OPTIVA OS preferences saved.")
        return redirect("optiva_app:settings")

    return render(
        request,
        "optiva_app/settings.html",
        {"prefs": prefs, "env_choices": AppPreference.ENV_CHOICES, "active_nav": "settings"},
    )


@require_POST
def toggle_theme_api(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        theme = data.get("theme", "dark")
    except ValueError:
        theme = "dark"
    if theme not in ("dark", "light"):
        theme = "dark"
    if request.user.is_authenticated:
        prefs, _ = AppPreference.objects.get_or_create(user=request.user)
        prefs.theme = theme
        prefs.save(update_fields=["theme"])
    request.session["optiva_theme"] = theme
    return JsonResponse({"ok": True, "theme": theme})
