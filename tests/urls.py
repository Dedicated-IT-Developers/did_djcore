from django.urls import include, path


urlpatterns = [
    path("auth/", include("did_djcore.auth.urls")),
    path("api/auth/", include("did_djcore.auth.api_urls")),
]
