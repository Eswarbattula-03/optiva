from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.cart.models import Wishlist
from apps.cart.services import merge_session_cart_into_user
from apps.core.mongo_store import log_user_activity
from apps.orders.models import Order

from .forms import AddressForm, OptivaLoginForm, ProfileUpdateForm, RegisterForm
from .models import Address, CustomerProfile, EmailVerificationToken


def _send_verification_email(request, user: User):
    token_obj = EmailVerificationToken.objects.create(user=user)
    verify_url = request.build_absolute_uri(
        reverse("accounts:verify_email", kwargs={"token": token_obj.token})
    )
    send_mail(
        subject="Verify your OPTIVA account",
        message=f"Welcome to OPTIVA TECHNOLOGIES, {user.first_name or user.username}!\n\n"
        f"Verify your email address by visiting:\n{verify_url}\n\n"
        f"Experience Beyond Reality.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=True,
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data["email"].lower()
            user.first_name = form.cleaned_data["first_name"]
            user.last_name = form.cleaned_data["last_name"]
            user.save()
            profile, _ = CustomerProfile.objects.get_or_create(user=user)
            profile.phone = form.cleaned_data.get("phone", "")
            profile.save(update_fields=["phone"])
            _send_verification_email(request, user)
            old_session_key = request.session.session_key
            login(request, user)
            if old_session_key:
                merge_session_cart_into_user(old_session_key, user)
            log_user_activity(
                "user_registered",
                user_id=user.id,
                metadata={"source": "web"},
                dedupe_key=f"user_registered:{user.id}",
                non_blocking=True,
            )
            messages.success(
                request,
                "Welcome to OPTIVA! Your account is ready. A verification link has been sent to your email.",
            )
            return redirect("accounts:profile")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    if request.method == "POST":
        post_data = request.POST.copy()
        identifier = post_data.get("username", "").strip()
        if "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                post_data["username"] = matched_user.username
        form = OptivaLoginForm(request, data=post_data)
        if form.is_valid():
            old_session_key = request.session.session_key
            user = form.get_user()
            login(request, user)
            if old_session_key:
                merge_session_cart_into_user(old_session_key, user)
            log_user_activity(
                "user_login",
                user_id=user.id,
                metadata={"source": "web"},
                non_blocking=True,
            )
            messages.success(request, f"Welcome back, {user.first_name or user.username}.")
            next_url = request.GET.get("next") or request.POST.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect("accounts:profile")
    else:
        form = OptivaLoginForm()
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    user_id = request.user.id if request.user.is_authenticated else None
    logout(request)
    if user_id is not None:
        log_user_activity(
            "user_logout",
            user_id=user_id,
            metadata={"source": "web"},
            non_blocking=True,
        )
    messages.info(request, "You have been signed out of OPTIVA.")
    return redirect("core:home")


def verify_email(request, token):
    token_obj = get_object_or_404(EmailVerificationToken, token=token)
    if token_obj.is_used:
        messages.info(request, "This verification link has already been used.")
    else:
        token_obj.is_used = True
        token_obj.save(update_fields=["is_used"])
        profile, _ = CustomerProfile.objects.get_or_create(user=token_obj.user)
        profile.email_verified = True
        profile.save(update_fields=["email_verified"])
        log_user_activity(
            "email_verified",
            user_id=token_obj.user_id,
            metadata={"source": "web"},
            dedupe_key=f"email_verified:{token_obj.id}",
            non_blocking=True,
        )
        messages.success(request, "Your OPTIVA email address is now verified!")
    return redirect("accounts:profile" if request.user.is_authenticated else "accounts:login")


@login_required
def resend_verification(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    if profile.email_verified:
        messages.info(request, "Your email is already verified.")
    else:
        _send_verification_email(request, request.user)
        messages.success(request, "A fresh verification link has been sent to your email address.")
    return redirect("accounts:profile")


@login_required
def profile_view(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            request.user.first_name = form.cleaned_data.get("first_name", "")
            request.user.last_name = form.cleaned_data.get("last_name", "")
            new_email = form.cleaned_data.get("email", "").lower()
            if new_email and new_email != request.user.email:
                request.user.email = new_email
                profile.email_verified = False
            request.user.save()
            form.save()
            messages.success(request, "Your OPTIVA profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileUpdateForm(
            instance=profile,
            initial={
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "email": request.user.email,
            },
        )
    recent_orders = Order.objects.filter(user=request.user)[:5]
    addresses = Address.objects.filter(user=request.user)
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related("product")[:4]
    return render(
        request,
        "accounts/account.html",
        {
            "profile": profile,
            "form": form,
            "recent_orders": recent_orders,
            "addresses": addresses,
            "wishlist_items": wishlist_items,
            "total_orders": Order.objects.filter(user=request.user).count(),
            "total_wishlist": Wishlist.objects.filter(user=request.user).count(),
        },
    )


@login_required
def address_manage(request):
    addresses = Address.objects.filter(user=request.user)
    if request.method == "POST":
        form = AddressForm(request.POST)
        if form.is_valid():
            addr = form.save(commit=False)
            addr.user = request.user
            addr.save()
            messages.success(request, "Shipping address saved.")
            return redirect("accounts:addresses")
    else:
        form = AddressForm(initial={"full_name": request.user.get_full_name()})
    return render(request, "accounts/addresses.html", {"addresses": addresses, "form": form})


@login_required
def address_delete(request, pk):
    addr = get_object_or_404(Address, pk=pk, user=request.user)
    addr.delete()
    messages.success(request, "Address removed.")
    return redirect("accounts:addresses")


@login_required
def address_set_default(request, pk):
    addr = get_object_or_404(Address, pk=pk, user=request.user)
    addr.is_default = True
    addr.save()
    messages.success(request, "Default shipping address updated.")
    return redirect("accounts:addresses")
