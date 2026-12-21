from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.core.validators import format_inr

from .services import get_or_create_cart


@api_view(["GET"])
def cart_summary_api(request):
    cart = get_or_create_cart(request)
    items = [
        {
            "id": item.id,
            "product_id": item.product_id,
            "product_name": item.product.name,
            "quantity": item.quantity,
            "selected_finish": item.selected_finish,
            "unit_price": float(item.product.price),
            "line_total": float(item.line_total),
        }
        for item in cart.items.select_related("product")
    ]
    return Response(
        {
            "item_count": cart.item_count,
            "subtotal": float(cart.subtotal),
            "subtotal_formatted": format_inr(cart.subtotal),
            "discount": float(cart.discount_amount),
            "shipping": float(cart.shipping_amount),
            "tax_included": float(cart.tax_amount),
            "grand_total": float(cart.grand_total),
            "grand_total_formatted": format_inr(cart.grand_total),
            "coupon": cart.coupon.code if cart.coupon else None,
            "items": items,
        }
    )


urlpatterns = [
    path("summary/", cart_summary_api, name="api-cart-summary"),
]
