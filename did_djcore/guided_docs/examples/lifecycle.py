"""Trusted consumer helpers; caller must authorize every target account."""
from did_djcore.auth.lifecycle import deactivate_account, reactivate_account
from did_djcore.auth.services import send_initial_password_setup, request_password_reset


def invite_new_account(request, user):
    """Requires a saved inactive user with an unusable password."""
    return send_initial_password_setup(request=request, user=user)


def deactivate_authorized_account(user):
    return deactivate_account(user=user)


def recover_authorized_account(request, user):
    account = reactivate_account(user=user)
    request_password_reset(request=request, email=account.email)
    return account
