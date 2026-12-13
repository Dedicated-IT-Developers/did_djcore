from pathlib import Path

from did_djcore.config.defaults import copy_defaults


def test_authoritative_configuration_reference_matches_package_defaults():
    reference = (
        Path(__file__).resolve().parents[1]
        / "did_djcore"
        / "guided_docs"
        / "CONFIGURATION.md"
    ).read_text(encoding="utf-8")
    core = copy_defaults()["CORE"]
    for key in (
        "AUTH_LOGIN_RATE",
        "AUTH_REGISTER_RATE",
        "AUTH_LOGIN_IDENTIFIER_RATE",
        "AUTH_REGISTER_IDENTIFIER_RATE",
        "AUTH_PASSWORD_RESET_RATE",
        "AUTH_PASSWORD_CHANGE_RATE",
        "AUTH_ACTIVATION_RESEND_RATE",
        "AUTH_INVITATION_NETWORK_RATE",
        "API_PUBLIC_RATE",
        "API_AUTHENTICATED_RATE",
        "API_LOGIN_RATE",
        "API_REGISTER_RATE",
        "API_RESET_RATE",
    ):
        assert f"{key}={core[key]}" in reference


def test_public_auth_route_switches_are_default_enabled_and_documented():
    reference = (
        Path(__file__).resolve().parents[1]
        / "did_djcore"
        / "guided_docs"
        / "CONFIGURATION.md"
    ).read_text(encoding="utf-8")
    core = copy_defaults()["CORE"]
    assert core["AUTH_PUBLIC_REGISTRATION_ENABLED"] is True
    assert core["AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED"] is True
    assert "`AUTH_PUBLIC_REGISTRATION_ENABLED` | `true`" in reference
    assert "`AUTH_PUBLIC_ACTIVATION_RESEND_ENABLED` | `true`" in reference
