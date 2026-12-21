from __future__ import annotations

from django.conf import settings
from django.http import HttpResponse
from django.utils.cache import patch_vary_headers
import ipaddress

from .config.origins import normalize_origin


class SecurityHeadersMiddleware:
    """Emit configurable browser policy headers on every response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        policy = getattr(settings, "CORE_PERMISSIONS_POLICY", "")
        if policy:
            response["Permissions-Policy"] = policy
        return response


def mark_private_response(response):
    """Apply configured no-cache semantics to an authorized private response."""
    value = getattr(settings, "CORE_PRIVATE_RESPONSE_CACHE_CONTROL", "private, no-store")
    normalized = str(value).lower()
    directives = {part.strip().split("=", 1)[0].strip() for part in normalized.split(",")}
    if (
        not value
        or any(char in str(value) for char in "\r\n")
        or {"public", "s-maxage"} & directives
        or not {"private", "no-store", "no-cache"} & directives
    ):
        raise ValueError(
            "CORE_PRIVATE_RESPONSE_CACHE_CONTROL must be a single-line private/no-cache value."
        )
    response["Cache-Control"] = str(value)
    response["Pragma"] = "no-cache"
    patch_vary_headers(response, ["Authorization", "Cookie"])
    return response


class CORSMiddleware:
    """Small, allow-list-only CORS middleware.

    It intentionally has no allow-all mode and only emits CORS headers for
    configured origins. Credentials remain disabled by default.
    """

    ALLOWED_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}
    ALLOWED_HEADERS = {"accept", "authorization", "content-type", "x-csrftoken", "x-requested-with"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        allowed = set(getattr(settings, "CORS_ALLOWED_ORIGINS", []))
        raw_origin = request.headers.get("Origin")
        try:
            origin = normalize_origin(raw_origin) if raw_origin else None
        except ValueError:
            origin = None
        is_api = request.path.startswith("/api/")
        is_allowed = bool(origin and origin in allowed and is_api)

        if request.method == "OPTIONS" and is_api:
            response = HttpResponse(status=204)
            requested_method = request.headers.get("Access-Control-Request-Method", "").upper()
            requested_headers = {
                value.strip().lower()
                for value in request.headers.get("Access-Control-Request-Headers", "").split(",")
                if value.strip()
            }
            if (requested_method and requested_method not in self.ALLOWED_METHODS) or not requested_headers.issubset(self.ALLOWED_HEADERS):
                response = HttpResponse(status=403)
                is_allowed = False
        else:
            response = self.get_response(request)

        if is_api:
            patch_vary_headers(response, ["Origin"])
            if request.method == "OPTIONS":
                patch_vary_headers(response, ["Access-Control-Request-Method", "Access-Control-Request-Headers"])
        if is_allowed:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response["Access-Control-Allow-Headers"] = "Accept, Authorization, Content-Type, X-CSRFToken, X-Requested-With"
            response["Access-Control-Max-Age"] = "86400"
            if getattr(settings, "CORE_REQUEST_ID_ENABLED", False):
                response["Access-Control-Expose-Headers"] = "X-Request-ID"
            if getattr(settings, "CORS_ALLOW_CREDENTIALS", False):
                response["Access-Control-Allow-Credentials"] = "true"
        return response


class TrustedProxyClientIPMiddleware:
    """Accept XFF only from an explicitly configured immediate proxy."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        core = getattr(settings, "CORE_CONFIG", {}).get("CORE", {})
        cidrs = core.get("TRUSTED_PROXY_CIDRS", [])
        if core.get("TRUST_PROXY") and cidrs:
            try:
                peer = ipaddress.ip_address(request.META.get("REMOTE_ADDR", ""))
                trusted = any(peer in ipaddress.ip_network(cidr) for cidr in cidrs)
                if trusted:
                    raw_chain = request.META.get("HTTP_X_FORWARDED_FOR", "")
                    chain = []
                    if raw_chain:
                        chain = [ipaddress.ip_address(value.strip()) for value in raw_chain.split(",")]
                    # Walk from Django toward the client, skipping only configured
                    # trusted proxies. Never trust a client-injected leftmost entry.
                    current = peer
                    for address in reversed(chain):
                        if not any(current in ipaddress.ip_network(cidr) for cidr in cidrs):
                            break
                        current = address
                    request.META["REMOTE_ADDR"] = str(current)
                    raw_proto = request.META.get("HTTP_X_FORWARDED_PROTO", "")
                    protocols = [value.strip().lower() for value in raw_proto.split(",") if value.strip()]
                    if protocols and all(value in {"http", "https"} for value in protocols):
                        request.META["wsgi.url_scheme"] = protocols[-1]
                        if hasattr(request, "scope"):
                            request.scope["scheme"] = protocols[-1]
            except ValueError:
                pass
        return self.get_response(request)
