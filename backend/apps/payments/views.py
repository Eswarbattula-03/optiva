import json

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.analytics.models import SiteAnalytics
from apps.core.mongo_store import log_analytics_event, log_user_activity
from apps.core.validators import staff_required
from apps.orders.models import Order

from .models import Payment, Refund
from .services import (
    create_razorpay_order,
    is_razorpay_configured,
    issue_razorpay_refund,
    verify_razorpay_signature,
    verify_webhook_signature,
)


def razorpay_checkout(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    if order.payment_status == "paid":
        return redirect("orders:confirmation", order_number=order.order_number)

    try:
        rzp_order = create_razorpay_order(
            order.total_amount,
            receipt=order.order_number,
            notes={"order_number": order.order_number, "customer": order.email},
        )
    except Exception as exc:
        messages.error(request, f"Unable to initiate payment gateway: {exc}")
        return redirect("payments:failure", order_number=order.order_number)

    payment, _ = Payment.objects.update_or_create(
        order=order,
        provider="razorpay",
        provider_order_id=rzp_order["id"],
        defaults={
            "user": order.user,
            "amount": order.total_amount,
            "currency": "INR",
            "status": "created",
            "raw_metadata": {"demo_mode": rzp_order.get("demo_mode", False)},
        },
    )
    return render(
        request,
        "payments/razorpay_checkout.html",
        {
            "order": order,
            "payment": payment,
            "razorpay_key_id": settings.RAZORPAY_KEY_ID,
            "razorpay_order_id": rzp_order["id"],
            "amount_paise": rzp_order["amount"],
            "is_configured": is_razorpay_configured(),
            "demo_mode": rzp_order.get("demo_mode", False),
        },
    )


@require_POST
def verify_payment(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    rzp_order_id = request.POST.get("razorpay_order_id", "").strip()
    rzp_payment_id = request.POST.get("razorpay_payment_id", "").strip()
    rzp_signature = request.POST.get("razorpay_signature", "").strip()

    payment = Payment.objects.filter(order=order, provider_order_id=rzp_order_id).first()
    if not payment:
        payment = Payment.objects.filter(order=order).first()

    if not is_razorpay_configured():
        messages.error(
            request,
            "Razorpay API credentials are not configured. Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in .env, or switch to Cash on Delivery.",
        )
        return redirect("payments:failure", order_number=order.order_number)

    if verify_razorpay_signature(rzp_order_id, rzp_payment_id, rzp_signature):
        if payment:
            payment.provider_payment_id = rzp_payment_id
            payment.provider_signature = rzp_signature
            payment.status = "captured"
            payment.save(update_fields=["provider_payment_id", "provider_signature", "status"])
        order.payment_status = "paid"
        order.status = "confirmed"
        order.save(update_fields=["payment_status", "status"])
        SiteAnalytics.objects.create(
            event_type="purchase",
            path=request.path,
            user=order.user,
            metadata={"order_number": order.order_number, "method": "razorpay", "amount": float(order.total_amount)},
        )
        log_user_activity(
            "payment_verified",
            user_id=order.user_id,
            metadata={"source": "web", "order_number": order.order_number, "method": "razorpay", "amount": float(order.total_amount)},
            dedupe_key=f"payment_verified:{order.order_number}",
            non_blocking=True,
        )
        log_analytics_event(
            "purchase",
            path=request.path,
            user_id=order.user_id,
            metadata={"source": "web", "order_number": order.order_number, "method": "razorpay", "amount": float(order.total_amount)},
            dedupe_key=f"purchase:{order.order_number}",
            non_blocking=True,
        )
        return redirect("payments:success", order_number=order.order_number)

    if payment:
        payment.status = "failed"
        payment.failure_reason = "Signature verification failed."
        payment.save(update_fields=["status", "failure_reason"])
    order.payment_status = "failed"
    order.save(update_fields=["payment_status"])
    return redirect("payments:failure", order_number=order.order_number)


@require_POST
def switch_to_cod(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    if order.payment_status == "paid":
        return redirect("orders:confirmation", order_number=order.order_number)
    order.payment_method = "cod"
    order.payment_status = "cod"
    order.status = "confirmed"
    order.save(update_fields=["payment_method", "payment_status", "status"])
    Payment.objects.get_or_create(
        order=order,
        provider="cod",
        defaults={
            "user": order.user,
            "amount": order.total_amount,
            "currency": "INR",
            "status": "cod_pending",
        },
    )
    messages.success(request, f"Order {order.order_number} switched to Cash on Delivery and confirmed.")
    return redirect("orders:confirmation", order_number=order.order_number)


def payment_success(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related("items", "payments"), order_number=order_number)
    return render(request, "payments/success.html", {"order": order})


def payment_failure(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related("payments"), order_number=order_number)
    return render(request, "payments/failure.html", {"order": order})


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    """Verify Razorpay webhook HMAC signature and sync order/payment states."""
    signature = request.META.get("HTTP_X_RAZORPAY_SIGNATURE", "")
    raw_body = request.body
    if not verify_webhook_signature(raw_body, signature):
        return HttpResponse("Invalid signature", status=400)

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except ValueError:
        return HttpResponse("Invalid JSON", status=400)

    event = payload.get("event", "")
    entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
    rzp_order_id = entity.get("order_id", "")
    rzp_payment_id = entity.get("id", "")

    payment = Payment.objects.filter(provider_order_id=rzp_order_id).select_related("order").first()
    if payment:
        if event == "payment.captured":
            payment.provider_payment_id = rzp_payment_id
            payment.status = "captured"
            payment.save(update_fields=["provider_payment_id", "status"])
            payment.order.payment_status = "paid"
            payment.order.status = "confirmed"
            payment.order.save(update_fields=["payment_status", "status"])
            log_analytics_event(
                "purchase",
                path=request.path,
                user_id=payment.order.user_id,
                metadata={"source": "webhook", "order_number": payment.order.order_number, "method": "razorpay", "amount": float(payment.order.total_amount)},
                dedupe_key=f"purchase:{payment.order.order_number}",
                non_blocking=True,
            )
        elif event == "payment.failed":
            payment.status = "failed"
            payment.failure_reason = entity.get("error_description", "Payment failed")
            payment.save(update_fields=["status", "failure_reason"])
            payment.order.payment_status = "failed"
            payment.order.save(update_fields=["payment_status"])
    return JsonResponse({"ok": True})


@staff_required
@require_POST
def process_refund(request, payment_id):
    payment = get_object_or_404(Payment.objects.select_related("order"), pk=payment_id)
    reason = request.POST.get("reason", "Customer requested refund").strip()
    try:
        result = issue_razorpay_refund(payment.provider_payment_id, payment.amount)
        Refund.objects.create(
            payment=payment,
            order=payment.order,
            amount=payment.amount,
            reason=reason,
            provider_refund_id=result.get("id", ""),
            status="processed",
            processed_by=request.user,
        )
        payment.status = "refunded"
        payment.save(update_fields=["status"])
        payment.order.payment_status = "refunded"
        payment.order.status = "refunded"
        payment.order.save(update_fields=["payment_status", "status"])
        messages.success(request, f"Refund processed for order {payment.order.order_number}.")
    except Exception as exc:
        messages.error(request, f"Refund failed: {exc}")
    return redirect("analytics:manage_payments")
