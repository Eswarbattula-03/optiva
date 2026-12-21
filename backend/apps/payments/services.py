"""Razorpay REST integration using Python stdlib (zero mandatory SDK dependency)."""
import base64
import hashlib
import hmac
import json
import urllib.error
import urllib.request

from django.conf import settings


def is_razorpay_configured() -> bool:
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def create_razorpay_order(amount_inr, receipt: str, notes: dict | None = None) -> dict:
    """Create a real Razorpay order in paise via HTTPS Basic Auth REST API."""
    amount_paise = int(round(float(amount_inr) * 100))
    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": receipt[:40],
        "payment_capture": 1,
        "notes": notes or {},
    }
    if not is_razorpay_configured():
        return {
            "id": f"order_demo_{receipt}",
            "amount": amount_paise,
            "currency": "INR",
            "status": "created",
            "demo_mode": True,
        }

    auth_token = base64.b64encode(
        f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}".encode("utf-8")
    ).decode("ascii")
    req = urllib.request.Request(
        "https://api.razorpay.com/v1/orders",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Basic {auth_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        data["demo_mode"] = False
        return data


def verify_razorpay_signature(order_id: str, payment_id: str, signature: str) -> bool:
    """Constant-time HMAC-SHA256 verification of Razorpay checkout signature."""
    if not settings.RAZORPAY_KEY_SECRET or not order_id or not payment_id or not signature:
        return False
    message = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    """Constant-time HMAC-SHA256 verification for Razorpay webhooks."""
    if not settings.RAZORPAY_WEBHOOK_SECRET or not signature:
        return False
    expected = hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def issue_razorpay_refund(payment_id: str, amount_inr) -> dict:
    """Create a refund via Razorpay REST API when configured."""
    if not is_razorpay_configured() or not payment_id or payment_id.startswith("pay_demo_"):
        return {"id": f"rfnd_manual_{payment_id or 'local'}", "status": "processed", "demo_mode": True}
    amount_paise = int(round(float(amount_inr) * 100))
    auth_token = base64.b64encode(
        f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}".encode("utf-8")
    ).decode("ascii")
    req = urllib.request.Request(
        f"https://api.razorpay.com/v1/payments/{payment_id}/refund",
        data=json.dumps({"amount": amount_paise}).encode("utf-8"),
        headers={
            "Authorization": f"Basic {auth_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))
