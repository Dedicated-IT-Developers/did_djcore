from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods, require_POST
from django.shortcuts import redirect, render

from .config import core_config, role_of, role_redirects
from .forms import (
    ActivationResendForm,
    ChangePasswordForm,
    LoginForm,
    PasswordResetRequestForm,
    RegistrationForm,
    SetNewPasswordForm,
)
from .rate_limit import email_key, ip_key, rate_limit
from .services import (
    activate_user,
    authenticate_user,
    change_password,
    confirm_password_reset,
    register_user,
    request_password_reset,
    resend_activation,
)
from .config import registration_role_field, registration_roles_enabled


@rate_limit(ip_key, lambda request: core_config("CORE.AUTH_LOGIN_RATE", "10/m"), methods=["POST"])
@rate_limit(email_key("email"), lambda request: core_config("CORE.AUTH_LOGIN_IDENTIFIER_RATE", "20/m"), methods=["POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect(core_config("CORE.LOGIN_REDIRECT_URL", "/"))

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate_user(request, form.cleaned_data["email"], form.cleaned_data["password"])
        if user is None:
            messages.error(request, "Invalid email or password.")
        elif not user.is_active:
            # Keep login responses neutral so an attacker cannot enumerate
            # registered-but-inactive accounts.
            messages.error(request, "Invalid email or password.")
        else:
            login(request, user)
            role = role_of(user)
            target = role_redirects().get(str(role), core_config("CORE.LOGIN_REDIRECT_URL", "/"))
            return redirect(target)

    return render(request, "core_auth/login.html", {"form": form})


@rate_limit(ip_key, lambda request: core_config("CORE.AUTH_REGISTER_RATE", "5/m"), methods=["POST"])
@rate_limit(email_key("email"), lambda request: core_config("CORE.AUTH_REGISTER_IDENTIFIER_RATE", "5/h"), methods=["POST"])
def register_view(request):
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            role = (
                form.cleaned_data.get(registration_role_field())
                if registration_roles_enabled()
                else None
            )
            register_user(
                request=request,
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password1"],
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                registration_role=role,
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
            return render(request, "core_auth/register.html", {"form": form})
        messages.success(request, "If registration is accepted, check your email to activate your account.")
        return redirect("core_auth:verification_sent")

    return render(request, "core_auth/register.html", {"form": form})


def verification_sent_view(request):
    return render(request, "core_auth/verification_sent.html")


@require_http_methods(["GET", "POST"])
@rate_limit(
    email_key("email"),
    lambda request: core_config("CORE.AUTH_ACTIVATION_RESEND_RATE", "3/h"),
    methods=["POST"]
)
def activation_resend_view(request):
    form = ActivationResendForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        resend_activation(request=request, email=form.cleaned_data["email"])
        messages.success(
            request,
            "If this email belongs to an account awaiting activation, "
            "an activation email will be sent.",
        )
        return redirect("core_auth:activation_resend")
    return render(request, "core_auth/activation_resend.html", {"form": form})


def activate_view(request, uidb64, token):
    user = activate_user(request=request, uidb64=uidb64, token=token)
    if user is None:
        messages.error(request, "This activation link is invalid or expired.")
    else:
        messages.success(request, "Your account is active. You may now sign in.")
    return redirect("core_auth:login")


@rate_limit(
    email_key("email"),
    lambda request: core_config("CORE.AUTH_PASSWORD_RESET_RATE", "5/m"),
    methods=["POST"]
)
def password_reset_request_view(request):
    form = PasswordResetRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        request_password_reset(request=request, email=form.cleaned_data["email"])
        messages.success(request, "If the email exists, a reset link has been sent.")
        return redirect("core_auth:login")
    return render(request, "core_auth/password_reset_request.html", {"form": form})


def password_reset_confirm_view(request, uidb64, token):
    form = SetNewPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = confirm_password_reset(
            request=request,
            uidb64=uidb64,
            token=token,
            password=form.cleaned_data["new_password"],
        )
        if user is None:
            form.add_error(None, "This password reset link is invalid or expired.")
        else:
            messages.success(request, "Password updated successfully.")
            return redirect("core_auth:login")
    return render(request, "core_auth/password_reset_confirm.html", {"form": form})


@login_required
@rate_limit(
    lambda request: f"user:{request.user.pk}",
    lambda request: core_config("CORE.AUTH_PASSWORD_CHANGE_RATE", "5/m"),
    methods=["POST"]
)
def change_password_view(request):
    form = ChangePasswordForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        change_password(request=request, user=request.user, password=form.cleaned_data["new_password"])
        logout(request)
        messages.success(request, "Password changed. Please sign in again.")
        return redirect("core_auth:login")
    return render(request, "core_auth/change_password.html", {"form": form})


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        logout(request)
    return redirect(core_config("CORE.LOGOUT_REDIRECT_URL", "/auth/login/"))
