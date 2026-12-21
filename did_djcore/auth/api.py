from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate

from rest_framework import serializers, status
from django.core.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView, exception_handler
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password
from rest_framework_simplejwt.views import TokenRefreshView

from .extensions import login_mode, registration_form
from .audit import audit
from .config import (
    registration_role_choices,
    registration_role_field,
    registration_roles_enabled,
    role_of,
)
from .services import (
    activate_user,
    change_password,
    complete_initial_password_setup,
    confirm_password_reset,
    register_user,
    request_password_reset,
)
from .throttling import (
    AuthenticatedRateThrottle,
    InvitationNetworkRateThrottle,
    InvitationSetupRateThrottle,
    LoginRateThrottle,
    PasswordResetRateThrottle,
    RegisterRateThrottle,
)
from .permissions import role_permission
from .api_keys import APIKeyScopePermission
from .rate_limit import consume, ip_key
from .config import core_config


def _rate_limited_response(retry_after):
    return Response(
        {"error": "rate_limited"},
        status=429,
        headers={"Retry-After": str(retry_after)},
    )


def api_exception_handler(exc, context):
    """Return stable API errors without exposing serializer internals."""
    response = exception_handler(exc, context)
    if response is None:
        return response
    if response.status_code == 400:
        response.data = {"error": "validation_error"}
    elif response.status_code == 401:
        response.data = {"error": "authentication_failed"}
    elif response.status_code == 403:
        response.data = {"error": "permission_denied"}
    elif response.status_code == 429:
        response.data = {"error": "rate_limited"}
    return response


class LoginSerializer(serializers.Serializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if login_mode() == "email_or_username":
            self.fields["email"] = serializers.CharField(max_length=254)

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if registration_form() is not None:
            self.fields["registration_fields"] = serializers.JSONField(required=False, write_only=True)
        if registration_roles_enabled():
            self.fields[registration_role_field()] = serializers.ChoiceField(
                choices=registration_role_choices()
            )


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)


class InitialPasswordSetupSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)


class RevocationAwareTokenRefreshSerializer(TokenRefreshSerializer):
    """Reject refresh credentials issued before the user's last password update."""

    def validate(self, attrs):
        refresh = self.token_class(attrs["refresh"])
        user_id = refresh.payload.get(api_settings.USER_ID_CLAIM)
        if not user_id:
            raise AuthenticationFailed("No active account found for the given token.")

        user_model = get_user_model()
        try:
            user = user_model.objects.get(**{api_settings.USER_ID_FIELD: user_id})
        except user_model.DoesNotExist as exc:
            raise AuthenticationFailed("No active account found for the given token.") from exc

        from .lifecycle import enabled, restricted
        if enabled() and (not user.is_active or restricted(user)):
            raise AuthenticationFailed("Account recovery required.")
        if api_settings.CHECK_REVOKE_TOKEN or enabled():
            claim = refresh.payload.get(api_settings.REVOKE_TOKEN_CLAIM)
            if claim != get_md5_hash_password(user.password):
                raise AuthenticationFailed("Token has been revoked.")
        return super().validate(attrs)


class RefreshAPIView(TokenRefreshView):
    serializer_class = RevocationAwareTokenRefreshSerializer


class LoginAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        allowed, retry_after = consume("api-login:" + ip_key(request), core_config("CORE.AUTH_LOGIN_RATE", "10/m"))
        if not allowed:
            return _rate_limited_response(retry_after)
        allowed, retry_after = consume("api-login-email:" + str(request.data.get("email", "")).strip().casefold()[:254], core_config("CORE.AUTH_LOGIN_IDENTIFIER_RATE", "20/m"))
        if not allowed:
            return _rate_limited_response(retry_after)
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request,
            email=serializer.validated_data["email"].strip().lower(),
            password=serializer.validated_data["password"],
        )

        if user is None:
            audit("api_login_failure", request, extra={"email": serializer.validated_data["email"]})
            return Response({"error": "invalid_credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            audit("api_login_failure", request, extra={"email": serializer.validated_data["email"]})
            return Response({"error": "invalid_credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        refresh = RefreshToken.for_user(user)
        refresh["user_id"] = str(user.pk)

        role = role_of(user)
        if role is not None:
            refresh["role"] = str(role)

        audit("api_login_success", request, user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated, APIKeyScopePermission]
    throttle_classes = [AuthenticatedRateThrottle]

    def post(self, request):
        token = request.data.get("refresh")
        if not token:
            return Response({"error": "refresh_token_required"}, status=400)
        try:
            refresh = RefreshToken(token)
            token_user_id = refresh.payload.get(api_settings.USER_ID_CLAIM)
            if token_user_id is None or str(token_user_id) != str(request.user.pk):
                return Response({"error": "refresh_token_not_owned"}, status=403)
            refresh.blacklist()
        except Exception:
            return Response({"error": "invalid_refresh_token"}, status=400)
        return Response({"status": "logged_out"})


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]

    def initial(self, request, *args, **kwargs):
        if not core_config("CORE.AUTH_PUBLIC_REGISTRATION_ENABLED", True):
            from rest_framework.exceptions import NotFound

            raise NotFound()
        return super().initial(request, *args, **kwargs)

    def http_method_not_allowed(self, request, *args, **kwargs):
        if not core_config("CORE.AUTH_PUBLIC_REGISTRATION_ENABLED", True):
            return Response({"error": "not_found"}, status=404)
        return super().http_method_not_allowed(request, *args, **kwargs)

    def post(self, request):
        allowed, retry_after = consume("api-register:" + ip_key(request), core_config("CORE.AUTH_REGISTER_RATE", "5/m"))
        if not allowed:
            return _rate_limited_response(retry_after)
        allowed, retry_after = consume("api-register-email:" + str(request.data.get("email", "")).strip().casefold()[:254], core_config("CORE.AUTH_REGISTER_IDENTIFIER_RATE", "5/h"))
        if not allowed:
            return _rate_limited_response(retry_after)
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            values = dict(serializer.validated_data)
            role = values.pop(registration_role_field(), None) if registration_roles_enabled() else None
            register_user(request=request, registration_role=role, **values)
        except (ValueError, ValidationError):
            return Response({"error": "validation_error"}, status=400)
        return Response(
            {"message": "Registration successful. Check your email to activate your account."},
            status=201,
        )


class ActivateAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        user = activate_user(request=request, uidb64=uidb64, token=token)
        if user is None:
            return Response({"error": "invalid_or_expired_token"}, status=400)
        return Response({"message": "Account activated."})


class InitialPasswordSetupAPIView(APIView):
    permission_classes = [AllowAny]

    def get_throttles(self):
        if self.request.method == "GET":
            return []
        return [InvitationNetworkRateThrottle(), InvitationSetupRateThrottle()]

    def get(self, request, uidb64, token):
        max_age = int(core_config("CORE.AUTH_VERIFY_HOURS", 24) * 3600)
        from .tokens import resolve_initial_password_token

        if resolve_initial_password_token(uidb64, token, max_age=max_age) is None:
            return Response({"error": "invalid_or_expired_invitation"}, status=400)
        return Response({
            "message": "Submit a new password to this endpoint to activate the account.",
            "required_field": "password",
        })

    def post(self, request, uidb64, token):
        max_age = int(core_config("CORE.AUTH_VERIFY_HOURS", 24) * 3600)
        from .tokens import resolve_initial_password_token

        if resolve_initial_password_token(uidb64, token, max_age=max_age) is None:
            return Response({"error": "invalid_or_expired_invitation"}, status=400)
        allowed, retry_after = consume(
            f"initial-password:{uidb64}",
            core_config("CORE.AUTH_PASSWORD_RESET_RATE", "5/m"),
        )
        if not allowed:
            return _rate_limited_response(retry_after)
        serializer = InitialPasswordSetupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = complete_initial_password_setup(
                request=request,
                uidb64=uidb64,
                token=token,
                password=serializer.validated_data["password"],
            )
        except (ValueError, ValidationError):
            user = None
        if user is None:
            return Response({"error": "invalid_or_expired_invitation"}, status=400)
        return Response({"message": "Password set and account activated."})


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetRateThrottle]

    def post(self, request):
        allowed, retry_after = consume(f"email:{request.data.get('email', '').strip().casefold()[:254]}", core_config("CORE.AUTH_PASSWORD_RESET_RATE", "5/m"))
        if not allowed:
            return _rate_limited_response(retry_after)
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(request=request, email=serializer.validated_data["email"])
        # Deliberately identical response for existing/non-existing emails.
        return Response({"message": "If the email exists, a reset link has been sent."})


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetRateThrottle]

    def post(self, request, uidb64, token):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = confirm_password_reset(
                request=request,
                uidb64=uidb64,
                token=token,
                password=serializer.validated_data["password"],
            )
        except Exception:
            user = None

        if user is None:
            return Response({"error": "invalid_or_expired_token"}, status=400)
        return Response({"message": "Password updated successfully."})


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated, APIKeyScopePermission]
    throttle_classes = [AuthenticatedRateThrottle]

    def post(self, request):
        allowed, retry_after = consume(f"user:{request.user.pk}", core_config("CORE.AUTH_PASSWORD_CHANGE_RATE", "5/m"))
        if not allowed:
            return _rate_limited_response(retry_after)
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response({"error": "validation_error"}, status=400)
        try:
            change_password(
                request=request,
                user=request.user,
                password=serializer.validated_data["new_password"],
            )
        except (ValueError, ValidationError):
            return Response({"error": "password_change_failed"}, status=400)
        return Response({"message": "Password updated successfully."})


class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated, APIKeyScopePermission]

    def get(self, request):
        return Response({
            "id": request.user.pk,
            "email": request.user.email,
            "role": role_of(request.user),
        })


class AdminOnlyAPIView(APIView):
    permission_classes = [IsAuthenticated, APIKeyScopePermission, role_permission("admin")]

    def get(self, request):
        return Response({"message": "Admin access granted."})
