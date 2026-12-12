import pytest
from django.test import RequestFactory

from did_djcore.auth.audit import audit


@pytest.mark.parametrize(
    ("path", "safe_path"),
    [
        (
            "/auth/activate/encoded-user/activation-secret/",
            "/auth/activate/[REDACTED]/[REDACTED]/",
        ),
        (
            "/api/auth/password-reset-confirm/encoded-user/reset-secret/",
            "/api/auth/password-reset-confirm/[REDACTED]/[REDACTED]/",
        ),
        (
            "/api/auth/invitation/set-password/encoded-user/invitation-secret/",
            "/api/auth/invitation/set-password/[REDACTED]/[REDACTED]/",
        ),
    ],
)
def test_audit_redacts_user_and_token_segments_from_auth_links(caplog, path, safe_path):
    caplog.set_level("INFO", logger="core.security")
    audit("account_activate_success", RequestFactory().get(path))

    audit_payload = caplog.records[-1].audit
    assert audit_payload["path"] == safe_path
    assert "encoded-user" not in caplog.text
    assert "activation-secret" not in caplog.text
    assert "reset-secret" not in caplog.text
    assert "invitation-secret" not in caplog.text
