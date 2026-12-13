from django.urls import path

from .views import (
    activate_view,
    activation_resend_view,
    change_password_view,
    login_view,
    logout_view,
    initial_password_setup_view,
    password_reset_confirm_view,
    password_reset_request_view,
    register_view,
    verification_sent_view,
)

app_name = "core_auth"

urlpatterns = [
    path("register/", register_view, name="register"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("activate/<uidb64>/<token>/", activate_view, name="activate"),
    path(
        "invitation/set-password/<uidb64>/<token>/",
        initial_password_setup_view,
        name="initial_password_setup",
    ),
    path("activation/resend/", activation_resend_view, name="activation_resend"),
    path("verification-sent/", verification_sent_view, name="verification_sent"),
    path("password-reset/", password_reset_request_view, name="password_reset_request"),
    path(
        "password-reset-confirm/<uidb64>/<token>/",
        password_reset_confirm_view,
        name="password_reset_confirm",
    ),
    path("change-password/", change_password_view, name="change_password"),
]
