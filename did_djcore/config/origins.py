from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit


_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def normalize_origin(value: str, *, require_https: bool = False, allow_subdomain_wildcard: bool = False) -> str:
    """Validate and canonicalize a serialized HTTP origin (no path or credentials)."""
    if not isinstance(value, str) or not value or value != value.strip() or value == "null":
        raise ValueError("Invalid origin.")
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        raise ValueError("Invalid origin.") from None
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.netloc
        or hostname is None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or "?" in value
        or "#" in value
        or any(character.isspace() for character in parsed.netloc)
    ):
        raise ValueError("Origin must contain only an HTTP scheme, host, and optional port.")
    scheme = parsed.scheme.lower()
    if require_https and scheme != "https":
        raise ValueError("Production origins must use https://.")
    if port == 0:
        raise ValueError("Origin port must be between 1 and 65535.")
    wildcard = hostname.startswith("*.")
    if wildcard:
        if not allow_subdomain_wildcard or hostname.count("*") != 1:
            raise ValueError("Wildcard origins are not permitted here.")
        normalized_base = normalize_origin(
            f"{scheme}://{hostname[2:]}{f':{port}' if port is not None else ''}",
            require_https=require_https,
        )
        return normalized_base.replace(f"{scheme}://", f"{scheme}://*.", 1)
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        try:
            normalized_host = hostname.encode("idna").decode("ascii").lower()
        except UnicodeError:
            raise ValueError("Invalid origin hostname.") from None
        if len(normalized_host) > 253 or any(not _LABEL.fullmatch(label) for label in normalized_host.split(".")):
            raise ValueError("Invalid origin hostname.")
    else:
        normalized_host = f"[{address.compressed}]" if address.version == 6 else address.compressed
    default_port = 80 if scheme == "http" else 443
    port_part = f":{port}" if port is not None and port != default_port else ""
    return f"{scheme}://{normalized_host}{port_part}"
