"""
did-djcore

A single Django foundation package for secure defaults, environment switching,
session/form authentication, optional REST/JWT authentication, caching,
logging, static files, CSP, and project-level overrides.

The package intentionally does not require a project-specific settings module.
Importing it from a project's settings.py applies the package defaults.
"""

from .config.runtime import ENV, IS_DEV, IS_PROD, IS_TEST  # noqa: F401
from .settings.builder import build_settings

# Export settings as normal Django settings.py names.
globals().update(build_settings())

__all__ = [name for name in globals() if name.isupper()]


def configure(overrides=None):
    """Rebuild and apply package settings with explicit project overrides."""
    values = build_settings(overrides or {})
    globals().update(values)
    return values
