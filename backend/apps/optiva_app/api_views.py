"""Token-authenticated REST API powering the OPTIVA native Android & iOS mobile apps."""
import os
import uuid
from datetime import timedelta

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import CustomerProfile
from apps.assistant.services import generate_ai_reply
from apps.cart.models import Cart, CartItem
from apps.core.models import HeroBanner
from apps.core.mongo_store import (
    log_ai_conversation,
    log_ai_interaction,
    log_analytics_event,
    log_user_activity,
)
from apps.core.validators import format_inr
from apps.orders.models import Order, OrderItem
from apps.payments.models import Payment
from apps.products.models import Product, ProductVideo

from .models import AppPreference, CloudFile, MeetingRoom, OptivaDevice, WorkspaceWindow
from .views import ALLOWED_CLOUD_EXTENSIONS, CLOUD_QUOTA_BYTES, MAX_CLOUD_FILE_MB, _seed_user_os


def _abs(request, file_field) -> str:
    if not file_field:
        return ""
    try:
        return request.build_absolute_uri(file_field.url)
    except Exception:
        return ""


def _serialize_user(user: User, prefs: AppPreference | None = None) -> dict:
    profile = CustomerProfile.objects.filter(user=user).first()
    if prefs is None:
        prefs, _ = AppPreference.objects.get_or_create(user=user)
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.get_full_name() or user.username,
        "phone": profile.phone if profile else "",
        "role": profile.role if profile else "customer",
        "theme": prefs.theme,
        "workspace_environment": prefs.workspace_environment,
        "notifications_enabled": prefs.notifications_enabled,
        "spatial_audio_enabled": prefs.spatial_audio_enabled,
        "auto_connect_devices": prefs.auto_connect_devices,
    }


def _serialize_device(d: OptivaDevice) -> dict:
    return {
        "id": d.id,
        "name": d.name,
        "device_type": d.device_type,
        "device_type_label": d.get_device_type_display(),
        "serial_number": d.serial_number,
        "firmware_version": d.firmware_version,
        "battery_level": d.battery_level,
        "signal_strength": d.signal_strength,
        "status": d.status,
        "calibrated": d.calibrated,
    }


def _serialize_product(request, p: Product) -> dict:
    img = p.primary_image
    return {
        "id": p.id,
        "name": p.name,
        "slug": p.slug,
        "sku": p.sku,
        "category": p.category.name,
        "category_slug": p.category.slug,
        "tagline": p.tagline,
        "short_description": p.short_description,
        "description": p.description,
        "price": float(p.price),
        "price_formatted": format_inr(p.price),
        "compare_at_price": float(p.compare_at_price) if p.compare_at_price else None,
        "stock": p.stock,
        "in_stock": p.in_stock,
        "badge": p.badge,
        "archetype": p.archetype,
        "weight": p.weight,
        "warranty": p.warranty,
        "finishes": p.available_finishes or [],
        "specifications": p.specifications or {},
        "highlights": p.highlights or [],
        "image_url": _abs(request, img.image) if img else "",
        "average_rating": p.average_rating,
    }


@api_view(["POST"])
@permission_classes([AllowAny])
def mobile_login(request):
    identifier = str(request.data.get("username", "")).strip()
    password = str(request.data.get("password", ""))
    if not identifier or not password:
        return Response({"ok": False, "error": "Username/email and password are required."}, status=400)
    if "@" in identifier:
        matched = User.objects.filter(email__iexact=identifier).first()
        if matched:
            identifier = matched.username
    user = authenticate(username=identifier, password=password)
    if not user:
        return Response({"ok": False, "error": "Invalid credentials."}, status=401)
    prefs = _seed_user_os(user)
    token, _ = Token.objects.get_or_create(user=user)
    log_user_activity(
        "user_login",
        user_id=user.id,
        metadata={"source": "mobile"},
        non_blocking=True,
    )
    return Response({"ok": True, "token": token.key, "user": _serialize_user(user, prefs)})


@api_view(["POST"])
@permission_classes([AllowAny])
def mobile_register(request):
    username = str(request.data.get("username", "")).strip()
    email = str(request.data.get("email", "")).strip().lower()
    password = str(request.data.get("password", ""))
    first_name = str(request.data.get("first_name", "")).strip()
    last_name = str(request.data.get("last_name", "")).strip()
    if not username or not email or len(password) < 8:
        return Response(
            {"ok": False, "error": "Username, valid email, and password (min 8 chars) are required."},
            status=400,
        )
    if User.objects.filter(username__iexact=username).exists():
        return Response({"ok": False, "error": "Username is already taken."}, status=400)
    if User.objects.filter(email__iexact=email).exists():
        return Response({"ok": False, "error": "Email is already registered."}, status=400)
    user = User.objects.create_user(
        username=username, email=email, password=password, first_name=first_name, last_name=last_name
    )
    prefs = _seed_user_os(user)
    token, _ = Token.objects.get_or_create(user=user)
    log_user_activity(
        "user_registered",
        user_id=user.id,
        metadata={"source": "mobile"},
        dedupe_key=f"user_registered:{user.id}",
        non_blocking=True,
    )
    return Response(
        {"ok": True, "token": token.key, "user": _serialize_user(user, prefs)},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mobile_logout(request):
    user_id = request.user.id
    Token.objects.filter(user=request.user).delete()
    log_user_activity(
        "user_logout",
        user_id=user_id,
        metadata={"source": "mobile"},
        non_blocking=True,
    )
    return Response({"ok": True})


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def mobile_me(request):
    prefs = _seed_user_os(request.user)
    if request.method == "PATCH":
        for field in ("first_name", "last_name"):
            if field in request.data:
                setattr(request.user, field, str(request.data[field]).strip()[:60])
        request.user.save()
        if "phone" in request.data and hasattr(request.user, "profile"):
            request.user.profile.phone = str(request.data["phone"]).strip()[:25]
            request.user.profile.save(update_fields=["phone"])
        if request.data.get("theme") in ("dark", "light"):
            prefs.theme = request.data["theme"]
        if request.data.get("workspace_environment") in dict(AppPreference.ENV_CHOICES):
            prefs.workspace_environment = request.data["workspace_environment"]
        for bf in ("notifications_enabled", "spatial_audio_enabled", "auto_connect_devices"):
            if bf in request.data:
                setattr(prefs, bf, bool(request.data[bf]))
        prefs.save()
    return Response({"ok": True, "user": _serialize_user(request.user, prefs)})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def mobile_dashboard(request):
    prefs = _seed_user_os(request.user)
    devices = list(OptivaDevice.objects.filter(user=request.user)[:4])
    storage_used = CloudFile.objects.filter(user=request.user).aggregate(t=Sum("file_size"))["t"] or 0
    hero = HeroBanner.objects.filter(placement="home_hero", is_active=True).first()
    featured = Product.objects.filter(is_active=True, is_featured=True).prefetch_related("images")[:4]
    meetings = MeetingRoom.objects.filter(host=request.user, is_active=True)[:3]
    return Response(
        {
            "ok": True,
            "user": _serialize_user(request.user, prefs),
            "connected_devices": sum(1 for d in devices if d.status == "connected"),
            "devices": [_serialize_device(d) for d in devices],
            "storage_used_mb": round(storage_used / (1024 * 1024), 2),
            "storage_quota_gb": 5,
            "hero_video_url": _abs(request, hero.video) if hero and hero.video else "",
            "hero_poster_url": _abs(request, hero.image) if hero and hero.image else "",
            "featured_products": [_serialize_product(request, p) for p in featured],
            "meetings": [
                {"id": m.id, "title": m.title, "room_code": m.room_code, "description": m.description}
                for m in meetings
            ],
        }
    )


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def mobile_devices(request):
    _seed_user_os(request.user)
    if request.method == "POST":
        name = str(request.data.get("name", "OPTIVA Vision Device")).strip()[:120]
        dtype = str(request.data.get("device_type", "headset"))
        serial = f"OPV-{uuid.uuid4().hex[:6].upper()}"
        dev = OptivaDevice.objects.create(
            user=request.user, name=name, device_type=dtype, serial_number=serial,
            status="connected", battery_level=100, signal_strength=98,
        )
        return Response({"ok": True, "device": _serialize_device(dev)}, status=201)
    devices = OptivaDevice.objects.filter(user=request.user)
    return Response({"ok": True, "devices": [_serialize_device(d) for d in devices]})


@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def mobile_device_detail(request, pk):
    dev = get_object_or_404(OptivaDevice, pk=pk, user=request.user)
    if request.method == "DELETE":
        dev.delete()
        return Response({"ok": True})
    action = request.data.get("action", "toggle")
    if action == "calibrate":
        dev.calibrated = True
    else:
        dev.status = "standby" if dev.status == "connected" else "connected"
    dev.last_synced = timezone.now()
    dev.save()
    return Response({"ok": True, "device": _serialize_device(dev)})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def mobile_workspace(request):
    prefs = _seed_user_os(request.user)
    if request.method == "POST":
        title = str(request.data.get("title", "Spatial Note")).strip()[:100]
        content = str(request.data.get("content", ""))
        wtype = str(request.data.get("window_type", "note"))
        win = WorkspaceWindow.objects.create(user=request.user, title=title, content=content, window_type=wtype)
        return Response(
            {"ok": True, "window": {"id": win.id, "title": win.title, "content": win.content, "window_type": win.window_type}},
            status=201,
        )
    wins = WorkspaceWindow.objects.filter(user=request.user)
    return Response(
        {
            "ok": True,
            "environment": prefs.workspace_environment,
            "windows": [
                {"id": w.id, "title": w.title, "content": w.content, "window_type": w.window_type, "pos_x": w.pos_x, "pos_y": w.pos_y}
                for w in wins
            ],
        }
    )


@api_view(["PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def mobile_workspace_detail(request, pk):
    win = get_object_or_404(WorkspaceWindow, pk=pk, user=request.user)
    if request.method == "DELETE":
        win.delete()
        return Response({"ok": True})
    if "content" in request.data:
        win.content = str(request.data["content"])
    if "title" in request.data:
        win.title = str(request.data["title"])[:100]
    win.save()
    return Response({"ok": True})


@api_view(["GET"])
@permission_classes([AllowAny])
def mobile_cinema(request):
    hero = HeroBanner.objects.filter(placement="home_hero", is_active=True).first()
    films = []
    if hero and hero.video:
        films.append(
            {
                "id": "brand-film",
                "title": "OPTIVA — Experience Beyond Reality",
                "subtitle": "Official Brand Film",
                "video_url": _abs(request, hero.video),
                "poster_url": _abs(request, hero.image),
            }
        )
    for v in ProductVideo.objects.select_related("product").all()[:10]:
        if v.video_file:
            films.append(
                {
                    "id": str(v.id),
                    "title": v.title,
                    "subtitle": v.product.name,
                    "video_url": _abs(request, v.video_file),
                    "poster_url": _abs(request, v.poster_image),
                }
            )
    return Response({"ok": True, "films": films})


@api_view(["GET"])
@permission_classes([AllowAny])
def mobile_products(request):
    qs = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images")
    q = request.query_params.get("q", "").strip()
    cat = request.query_params.get("category", "").strip()
    if q:
        qs = qs.filter(name__icontains=q)
    if cat:
        qs = qs.filter(category__slug=cat)
    return Response({"ok": True, "products": [_serialize_product(request, p) for p in qs]})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def mobile_cart(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    if request.method == "POST":
        action = request.data.get("action", "add")
        if action == "add":
            product = get_object_or_404(Product, pk=request.data.get("product_id"), is_active=True)
            qty = max(1, int(request.data.get("quantity", 1)))
            finish = str(request.data.get("selected_finish", ""))[:60]
            item, created = CartItem.objects.get_or_create(
                cart=cart, product=product, selected_finish=finish,
                defaults={"quantity": min(qty, max(product.stock, 1))},
            )
            if not created:
                item.quantity = min(item.quantity + qty, max(product.stock, 1))
                item.save(update_fields=["quantity"])
        elif action == "remove":
            CartItem.objects.filter(pk=request.data.get("item_id"), cart=cart).delete()
    items = [
        {
            "id": i.id,
            "product_id": i.product_id,
            "name": i.product.name,
            "selected_finish": i.selected_finish,
            "quantity": i.quantity,
            "unit_price": float(i.product.price),
            "line_total": float(i.line_total),
            "line_total_formatted": format_inr(i.line_total),
            "image_url": _abs(request, i.product.primary_image.image) if i.product.primary_image else "",
        }
        for i in cart.items.select_related("product")
    ]
    return Response(
        {
            "ok": True,
            "item_count": cart.item_count,
            "subtotal_formatted": format_inr(cart.subtotal),
            "grand_total_formatted": format_inr(cart.grand_total),
            "grand_total": float(cart.grand_total),
            "items": items,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mobile_checkout(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = list(cart.items.select_related("product"))
    if not items:
        return Response({"ok": False, "error": "Your bag is empty."}, status=400)
    method = request.data.get("payment_method", "cod")
    if method not in ("cod", "razorpay"):
        method = "cod"
    with transaction.atomic():
        order = Order.objects.create(
            user=request.user,
            email=request.user.email or "customer@optiva.tech",
            full_name=str(request.data.get("full_name") or request.user.get_full_name() or request.user.username),
            phone=str(request.data.get("phone") or "+91 98765 00000"),
            shipping_line1=str(request.data.get("address") or "OPTIVA Express Delivery"),
            shipping_city=str(request.data.get("city") or "Bengaluru"),
            shipping_state=str(request.data.get("state") or "Karnataka"),
            shipping_postal_code=str(request.data.get("postal_code") or "560001"),
            shipping_country="India",
            subtotal=cart.subtotal,
            discount_amount=cart.discount_amount,
            shipping_amount=cart.shipping_amount,
            tax_amount=cart.tax_amount,
            total_amount=cart.grand_total,
            payment_method=method,
            payment_status="cod" if method == "cod" else "pending",
            status="confirmed" if method == "cod" else "pending",
            estimated_delivery=(timezone.now() + timedelta(days=5)).date(),
        )
        order.tracking_number = f"OPVTRK{order.id:06d}"
        order.save(update_fields=["tracking_number"])
        for it in items:
            OrderItem.objects.create(
                order=order, product=it.product, product_name=it.product.name,
                product_sku=it.product.sku, selected_finish=it.selected_finish,
                unit_price=it.product.price, quantity=it.quantity, line_total=it.line_total,
            )
            Product.objects.filter(pk=it.product_id).update(
                stock=F("stock") - it.quantity, sold_count=F("sold_count") + it.quantity
            )
        Payment.objects.create(
            order=order, user=request.user, provider=method, amount=order.total_amount,
            status="cod_pending" if method == "cod" else "created",
        )
        cart.items.all().delete()
    log_user_activity(
        "order_placed",
        user_id=request.user.id,
        metadata={"source": "mobile", "order_number": order.order_number, "payment_method": method, "amount": float(order.total_amount)},
        dedupe_key=f"order_placed:{order.order_number}",
        non_blocking=True,
    )
    if method == "cod":
        log_analytics_event(
            "purchase",
            path=request.path,
            user_id=request.user.id,
            metadata={"source": "mobile", "order_number": order.order_number, "method": "cod", "amount": float(order.total_amount)},
            dedupe_key=f"purchase:{order.order_number}",
            non_blocking=True,
        )
    return Response(
        {
            "ok": True,
            "order_number": order.order_number,
            "tracking_number": order.tracking_number,
            "total_formatted": format_inr(order.total_amount),
            "status": order.get_status_display(),
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def mobile_orders(request):
    orders = Order.objects.filter(user=request.user)[:20]
    return Response(
        {
            "ok": True,
            "orders": [
                {
                    "order_number": o.order_number,
                    "total_formatted": format_inr(o.total_amount),
                    "status": o.get_status_display(),
                    "payment_status": o.get_payment_status_display(),
                    "created_at": o.created_at.strftime("%b %d, %Y"),
                }
                for o in orders
            ],
        }
    )


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def mobile_cloud(request):
    if request.method == "POST":
        f = request.FILES.get("file")
        if not f:
            return Response({"ok": False, "error": "No file attached."}, status=400)
        ext = os.path.splitext(f.name)[1].lower()
        if ext not in ALLOWED_CLOUD_EXTENSIONS:
            return Response({"ok": False, "error": f"Extension {ext} not permitted."}, status=400)
        if f.size > MAX_CLOUD_FILE_MB * 1024 * 1024:
            return Response({"ok": False, "error": f"Max size is {MAX_CLOUD_FILE_MB} MB."}, status=400)
        title = str(request.data.get("title") or os.path.splitext(f.name)[0])[:180]
        folder = str(request.data.get("folder") or "Documents")
        cf = CloudFile.objects.create(
            user=request.user, title=title, folder=folder, file=f,
            file_size=f.size, file_ext=ext.lstrip(".").upper(),
        )
        return Response({"ok": True, "id": cf.id, "title": cf.title}, status=201)

    files = CloudFile.objects.filter(user=request.user)
    used = files.aggregate(t=Sum("file_size"))["t"] or 0
    return Response(
        {
            "ok": True,
            "used_mb": round(used / (1024 * 1024), 2),
            "quota_mb": round(CLOUD_QUOTA_BYTES / (1024 * 1024)),
            "files": [
                {
                    "id": f.id,
                    "title": f.title,
                    "folder": f.folder,
                    "file_ext": f.file_ext,
                    "human_size": f.human_size,
                    "is_starred": f.is_starred,
                    "url": _abs(request, f.file),
                }
                for f in files
            ],
        }
    )


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def mobile_cloud_delete(request, pk):
    cf = get_object_or_404(CloudFile, pk=pk, user=request.user)
    cf.file.delete(save=False)
    cf.delete()
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([AllowAny])
def mobile_assistant_chat(request):
    msg = str(request.data.get("message", "")).strip()
    if not msg:
        return Response({"ok": False, "error": "Message required."}, status=400)
    reply, provider, suggestions = generate_ai_reply(msg)
    user_id = request.user.id if request.user.is_authenticated else None
    conv_id = str(request.data.get("conversation_id") or uuid.uuid4()).strip()[:120]
    turn_id = uuid.uuid4().hex
    log_ai_conversation(
        session_id=conv_id,
        user_id=user_id,
        title=msg[:60],
        metadata={"source": "mobile"},
        non_blocking=True,
    )
    log_ai_interaction(
        conversation_id=conv_id,
        user_id=user_id,
        role="user",
        content=msg,
        provider=provider,
        dedupe_key=f"mob_msg:{turn_id}:u",
        non_blocking=True,
    )
    log_ai_interaction(
        conversation_id=conv_id,
        user_id=user_id,
        role="assistant",
        content=reply,
        provider=provider,
        dedupe_key=f"mob_msg:{turn_id}:a",
        non_blocking=True,
    )
    log_analytics_event(
        event_type="ai_query",
        path=request.path,
        user_id=user_id,
        metadata={"provider": provider, "source": "mobile"},
        dedupe_key=f"mob_ai_query:{turn_id}",
        non_blocking=True,
    )
    return Response({"ok": True, "reply": reply, "provider": provider, "suggested_products": suggestions})
