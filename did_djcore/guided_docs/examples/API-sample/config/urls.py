
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # Required for activation/password-reset links.
    path("auth/",include("did_djcore.auth.urls"),),
    # Package JWT/API authentication.
    path("api/auth/",include("did_djcore.auth.api_urls"),),
    # Users app pages
    path("", include("users.urls")),
    # Customers app 
    path("", include("customers.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
