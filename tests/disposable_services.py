"""Guards for destructive database/cache integration tests."""

from __future__ import annotations

import json
import os
import subprocess
from urllib.parse import urlsplit

import pytest


_SERVICE_PORTS = {"postgres": 5432, "mysql": 3306, "redis": 6379}


def require_disposable_service(kind: str, url: str) -> None:
    """Require loopback URL + labelled Docker container + matching mapped port."""
    if kind not in _SERVICE_PORTS:
        pytest.fail("refusing integration test: unsupported disposable service")

    container = os.getenv(f"DID_DJCORE_DISPOSABLE_{kind.upper()}_CONTAINER")
    if not container:
        pytest.skip(f"set DID_DJCORE_DISPOSABLE_{kind.upper()}_CONTAINER to the isolated service")

    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        pytest.fail(f"refusing integration test: invalid {kind} service URL")
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or port is None:
        pytest.fail(f"refusing integration test: {kind} URL must use a mapped loopback port")

    inspected = subprocess.run(
        ["docker", "inspect", "--format", "{{json .}}", container],
        capture_output=True,
        text=True,
        check=False,
    )
    if inspected.returncode != 0:
        pytest.fail(f"refusing integration test: isolated {kind} container could not be inspected")
    try:
        details = json.loads(inspected.stdout)
        if isinstance(details, list):
            if len(details) != 1:
                raise ValueError
            details = details[0]
        if not isinstance(details, dict):
            raise ValueError
    except (TypeError, ValueError, json.JSONDecodeError):
        pytest.fail(f"refusing integration test: invalid {kind} container inspection result")

    labels = details.get("Config", {}).get("Labels") or {}
    if labels.get("did-djcore.disposable") != "true":
        pytest.fail(f"refusing integration test: {kind} container lacks disposable label")

    container_port = f"{_SERVICE_PORTS[kind]}/tcp"
    bindings = details.get("NetworkSettings", {}).get("Ports", {}).get(container_port) or []
    mapped_ports = {binding.get("HostPort") for binding in bindings if isinstance(binding, dict)}
    if str(port) not in mapped_ports:
        pytest.fail(f"refusing integration test: {kind} URL port is not mapped from the labelled container")
