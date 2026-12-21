from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("confirmation/<str:order_number>/", views.order_confirmation, name="confirmation"),
    path("track/", views.order_tracking, name="tracking"),
    path("history/", views.order_history, name="history"),
    path("invoice/<str:order_number>/", views.order_invoice, name="invoice"),
]
