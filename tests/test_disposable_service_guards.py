from __future__ import annotations

import json

import pytest

from tests.disposable_services import require_disposable_service


def _inspect_result(*, label="true", host_port="55432", returncode=0, output=None):
    if output is None:
        output = json.dumps(
            {
                "Config": {"Labels": {"did-djcore.disposable": label}},
                "NetworkSettings": {
                    "Ports": {"5432/tcp": [{"HostIp": "0.0.0.0", "HostPort": host_port}]}
                },
            }
        )
    return type("Result", (), {"returncode": returncode, "stdout": output})()


def _mock_inspect(monkeypatch, result):
    calls = []

    def run(args, **kwargs):
        calls.append((args, kwargs))
        return result

    monkeypatch.setenv("DID_DJCORE_DISPOSABLE_POSTGRES_CONTAINER", "container-id")
    monkeypatch.setattr("tests.disposable_services.subprocess.run", run)
    return calls


def test_disposable_database_guard_accepts_only_labeled_container_mapped_port(monkeypatch):
    calls = _mock_inspect(monkeypatch, _inspect_result())

    require_disposable_service("postgres", "postgresql://test:test@127.0.0.1:55432/postgres")

    assert len(calls) == 1
    assert calls[0][0][:3] == ["docker", "inspect", "--format"]


@pytest.mark.parametrize(
    "url", ["postgresql://test:test@db.example.test:55432/postgres", "postgresql://test:test@127.0.0.1/postgres"]
)
def test_disposable_database_guard_rejects_non_loopback_or_unmapped_url_before_inspect(monkeypatch, url):
    calls = _mock_inspect(monkeypatch, _inspect_result())

    with pytest.raises(pytest.fail.Exception):
        require_disposable_service("postgres", url)

    assert calls == []


def test_disposable_database_guard_rejects_wrong_host_port(monkeypatch):
    calls = _mock_inspect(monkeypatch, _inspect_result(host_port="55432"))

    with pytest.raises(pytest.fail.Exception):
        require_disposable_service("postgres", "postgresql://test:test@127.0.0.1:5432/postgres")

    assert len(calls) == 1


def test_disposable_database_guard_rejects_unlabeled_container(monkeypatch):
    _mock_inspect(monkeypatch, _inspect_result(label="false"))

    with pytest.raises(pytest.fail.Exception):
        require_disposable_service("postgres", "postgresql://test:test@127.0.0.1:55432/postgres")


def test_redis_guard_uses_mapped_port_and_disposable_container_label(monkeypatch):
    _mock_inspect(monkeypatch, _inspect_result(host_port="56379"))
    monkeypatch.setenv("DID_DJCORE_DISPOSABLE_REDIS_CONTAINER", "redis-container")
    monkeypatch.setattr(
        "tests.disposable_services.subprocess.run",
        lambda args, **kwargs: _inspect_result(
            output=json.dumps(
                {
                    "Config": {"Labels": {"did-djcore.disposable": "true"}},
                    "NetworkSettings": {"Ports": {"6379/tcp": [{"HostIp": "0.0.0.0", "HostPort": "56379"}]}},
                }
            )
        ),
    )

    require_disposable_service("redis", "redis://127.0.0.1:56379/0")


def test_redis_guard_rejects_existing_local_service_port(monkeypatch):
    monkeypatch.setenv("DID_DJCORE_DISPOSABLE_REDIS_CONTAINER", "redis-container")
    monkeypatch.setattr(
        "tests.disposable_services.subprocess.run",
        lambda args, **kwargs: _inspect_result(
            output=json.dumps(
                {
                    "Config": {"Labels": {"did-djcore.disposable": "true"}},
                    "NetworkSettings": {"Ports": {"6379/tcp": [{"HostIp": "0.0.0.0", "HostPort": "56379"}]}},
                }
            )
        ),
    )

    with pytest.raises(pytest.fail.Exception):
        require_disposable_service("redis", "redis://127.0.0.1:6379/0")
