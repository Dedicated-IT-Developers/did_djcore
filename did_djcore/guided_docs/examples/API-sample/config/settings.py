from did_djcore import *  # noqa: F403

INSTALLED_APPS += [  # noqa: F405
    "users",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]  # noqa: F405
