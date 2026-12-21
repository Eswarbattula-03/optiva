from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("razorpay/<str:order_number>/", views.razorpay_checkout, name="razorpay_checkout"),
    path("verify/<str:order_number>/", views.verify_payment, name="verify"),
    path("switch-cod/<str:order_number>/", views.switch_to_cod, name="switch_cod"),
    path("success/<str:order_number>/", views.payment_success, name="success"),
    path("failure/<str:order_number>/", views.payment_failure, name="failure"),
    path("webhook/razorpay/", views.razorpay_webhook, name="webhook"),
    path("refund/<int:payment_id>/", views.process_refund, name="process_refund"),
]
