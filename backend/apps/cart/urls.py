from django.urls import path

from . import views

app_name = "cart"

urlpatterns = [
    path("", views.cart_view, name="view"),
    path("add/<int:product_id>/", views.add_to_cart, name="add"),
    path("item/<int:item_id>/update/", views.update_cart_item, name="update_item"),
    path("item/<int:item_id>/remove/", views.remove_cart_item, name="remove_item"),
    path("coupon/apply/", views.apply_coupon, name="apply_coupon"),
    path("coupon/remove/", views.remove_coupon, name="remove_coupon"),
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("wishlist/toggle/<int:product_id>/", views.toggle_wishlist, name="toggle_wishlist"),
]
