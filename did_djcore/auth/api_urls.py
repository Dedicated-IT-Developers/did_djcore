from django.urls import path

from .api import (
    ActivateAPIView,
    AdminOnlyAPIView,
    ChangePasswordAPIView,
    LoginAPIView,
    LogoutAPIView,
    InitialPasswordSetupAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    ProfileAPIView,
    RefreshAPIView,
    RegisterAPIView,
)

app_name = "core_api"

urlpatterns = [
    path("login/", LoginAPIView.as_view(), name="login"),
    path("refresh/", RefreshAPIView.as_view(), name="refresh"),
    path("logout/", LogoutAPIView.as_view(), name="logout"),
    path("register/", RegisterAPIView.as_view(), name="register"),
    path("activate/<uidb64>/<token>/", ActivateAPIView.as_view(), name="activate"),
    path(
        "invitation/set-password/<uidb64>/<token>/",
        InitialPasswordSetupAPIView.as_view(),
        name="initial_password_setup",
    ),
    path("password-reset/", PasswordResetRequestAPIView.as_view(), name="password_reset"),
    path(
        "password-reset-confirm/<uidb64>/<token>/",
        PasswordResetConfirmAPIView.as_view(),
        name="password_reset_confirm",
    ),
    path("change-password/", ChangePasswordAPIView.as_view(), name="change_password"),
    path("profile/", ProfileAPIView.as_view(), name="profile"),
    path("admin-only/", AdminOnlyAPIView.as_view(), name="admin_only"),
]
