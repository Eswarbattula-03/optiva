"""OPTIVA AI Shopping Assistant — Real Gemini / OpenAI REST integration + intelligent DB fallback."""
import json
import re
import urllib.error
import urllib.request

from django.conf import settings
from django.db.models import Q

from apps.core.validators import format_inr
from apps.products.models import Product


def _find_relevant_products(query: str, limit: int = 4) -> list[Product]:
    qs = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images")
    q_low = query.lower()

    # Budget detection e.g. "under 50000" or "below ₹1,00,000"
    budget_match = re.search(r"(?:under|below|budget|less than|max)\s*₹?\s*([\d,]+)", q_low)
    if budget_match:
        try:
            max_price = float(budget_match.group(1).replace(",", ""))
            qs = qs.filter(price__lte=max_price)
        except ValueError:
            pass

    tokens = [
        t for t in re.findall(r"[a-z0-9]+", q_low)
        if len(t) >= 3 and t not in {"the", "for", "and", "with", "best", "show", "find", "under", "below", "want", "need", "optiva", "compare", "what", "which", "how", "about", "tell", "give"}
    ]
    if tokens:
        cond = Q()
        for tok in tokens[:6]:
            cond |= (
                Q(name__icontains=tok)
                | Q(tagline__icontains=tok)
                | Q(short_description__icontains=tok)
                | Q(description__icontains=tok)
                | Q(category__name__icontains=tok)
            )
        matched = list(qs.filter(cond).distinct()[:limit])
        if matched:
            return matched

    if any(k in q_low for k in ("cheap", "affordable", "budget", "entry")):
        return list(qs.order_by("price")[:limit])
    if any(k in q_low for k in ("flagship", "best", "pro", "premium", "top")):
        return list(qs.order_by("-is_featured", "-price")[:limit])
    return list(qs.order_by("-is_featured", "-sold_count")[:limit])


def _serialize_suggestion(product: Product) -> dict:
    img = product.primary_image
    return {
        "id": product.id,
        "name": product.name,
        "slug": product.slug,
        "category": product.category.name,
        "price": format_inr(product.price),
        "tagline": product.tagline or product.short_description[:80],
        "url": product.get_absolute_url(),
        "image": img.image.url if img else "",
    }


def _build_catalog_context(products: list[Product]) -> str:
    lines = []
    for p in products:
        specs = ", ".join(f"{k}: {v}" for k, v in list((p.specifications or {}).items())[:4])
        lines.append(
            f"- {p.name} ({p.category.name}) | {format_inr(p.price)} | Stock: {p.stock} | {p.short_description}"
            + (f" | Specs: {specs}" if specs else "")
        )
    return "\n".join(lines)


def _call_gemini(user_query: str, catalog_context: str) -> str:
    api_key = settings.GEMINI_API_KEY
    model = settings.GEMINI_MODEL or "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    system_prompt = (
        "You are OPTIVA AI, the luxury concierge and spatial-computing hardware specialist for OPTIVA TECHNOLOGIES "
        "(Tagline: EXPERIENCE BEYOND REALITY.). Be concise, premium, accurate, and helpful. "
        "Recommend only real products from the catalog below with their exact INR prices.\n\n"
        f"OPTIVA Product Catalog:\n{catalog_context}"
    )
    payload = {
        "contents": [{"parts": [{"text": f"{system_prompt}\n\nCustomer question: {user_query}"}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 450},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def _call_openai(user_query: str, catalog_context: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL or "gpt-4o-mini",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are OPTIVA AI, the premium concierge for OPTIVA TECHNOLOGIES "
                    "(EXPERIENCE BEYOND REALITY.). Be concise, helpful, and recommend real "
                    f"products from this catalog with INR prices:\n{catalog_context}"
                ),
            },
            {"role": "user", "content": user_query},
        ],
        "temperature": 0.6,
        "max_tokens": 450,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()


def _fallback_response(user_query: str, relevant: list[Product]) -> str:
    q = user_query.lower()

    if any(k in q for k in ("shipping", "delivery", "dispatch", "days")):
        return (
            "OPTIVA offers **free express insured shipping across India** on all orders above ₹25,000 "
            "(₹499 otherwise). Orders are precision-inspected and typically arrive within **3–5 business days**. "
            "You can track your shipment anytime from **Order Tracking** using your order number (e.g. `OPT-XXXXXXXX`)."
        )
    if any(k in q for k in ("warranty", "care", "return", "refund")):
        return (
            "Every OPTIVA flagship includes our **2-Year OPTIVA Care+ Warranty** covering optics, sensors, "
            "and neural hardware defects. Returns and exchanges are accepted within **14 days** of delivery. "
            "Razorpay refunds are processed directly back to your original payment method."
        )
    if any(k in q for k in ("payment", "razorpay", "cod", "upi", "emi", "card")):
        return (
            "We accept **UPI, Credit/Debit Cards, NetBanking, and Wallets via Razorpay** with HMAC-SHA256 "
            "verified security, plus **Cash on Delivery (COD)** across serviceable Indian PIN codes. "
            "Try coupon code **`OPTIVA10`** at checkout for 10% off your order!"
        )
    if any(k in q for k in ("coupon", "discount", "offer", "promo", "code")):
        return (
            "You can unlock exclusive savings using promo code **`OPTIVA10`** (10% off orders above ₹10,000) "
            "or **`BEYOND5000`** (₹5,000 off orders above ₹50,000) right inside your shopping bag!"
        )
    if "compare" in q and len(relevant) >= 2:
        p1, p2 = relevant[0], relevant[1]
        lines = [
            f"Here is a quick side-by-side comparison of **{p1.name}** vs **{p2.name}**:",
            f"• **Price:** {format_inr(p1.price)} vs {format_inr(p2.price)}",
            f"• **Category:** {p1.category.name} vs {p2.category.name}",
            f"• **Weight:** {p1.weight or 'N/A'} vs {p2.weight or 'N/A'}",
            f"• **Availability:** {'In stock' if p1.in_stock else 'Out of stock'} vs {'In stock' if p2.in_stock else 'Out of stock'}",
            "\nYou can open our full **Compare Matrix** from any product page to inspect every optical and neural specification.",
        ]
        return "\n".join(lines)

    if relevant:
        bullet_lines = [
            f"• **{p.name}** ({format_inr(p.price)}) — {p.short_description}"
            for p in relevant[:3]
        ]
        return (
            "Based on the OPTIVA catalog, here are my top recommendations for you:\n\n"
            + "\n".join(bullet_lines)
            + "\n\nClick any device card below to inspect it in **Interactive 3D**, compare specifications, or add it directly to your bag."
        )

    return (
        "Welcome to **OPTIVA AI** — your spatial computing concierge. "
        "Ask me to recommend hardware by budget, compare two devices, explain micro-OLED optics, "
        "or help with shipping, warranties, Razorpay payments, and promo codes."
    )


def generate_ai_reply(user_query: str) -> tuple[str, str, list[dict]]:
    all_products = list(Product.objects.filter(is_active=True).select_related("category")[:15])
    relevant = _find_relevant_products(user_query, limit=4)
    catalog_context = _build_catalog_context(all_products)
    suggestions = [_serialize_suggestion(p) for p in relevant]

    preferred = settings.AI_PROVIDER
    providers = []
    if preferred == "openai":
        if settings.OPENAI_API_KEY:
            providers.append("openai")
        if settings.GEMINI_API_KEY:
            providers.append("gemini")
    else:
        if settings.GEMINI_API_KEY:
            providers.append("gemini")
        if settings.OPENAI_API_KEY:
            providers.append("openai")

    for provider in providers:
        try:
            if provider == "gemini":
                return _call_gemini(user_query, catalog_context), f"gemini:{settings.GEMINI_MODEL}", suggestions
            if provider == "openai":
                return _call_openai(user_query, catalog_context), f"openai:{settings.OPENAI_MODEL}", suggestions
        except (urllib.error.URLError, KeyError, ValueError, TimeoutError):
            continue

    return _fallback_response(user_query, relevant), "optiva-fallback", suggestions
