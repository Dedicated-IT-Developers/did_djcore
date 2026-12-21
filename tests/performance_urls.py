from django.conf import settings
from django.http import JsonResponse
from django.urls import include, path


def probe(request):
    return JsonResponse({"authenticated": request.user.is_authenticated})


urlpatterns = [path("probe/", probe), path("auth/", include("did_djcore.auth.urls"))]
if settings.CORE_CONFIG["CORE"]["ENABLE_API"]:
    urlpatterns.append(path("api/auth/", include("did_djcore.auth.api_urls")))

    from rest_framework.views import APIView
    from rest_framework.response import Response
    class KeyProbe(APIView):
        api_key_scopes = ("profile",)
        def get(self, request):
            return Response({"authenticated":request.user.is_authenticated})
    urlpatterns.append(path("key-probe/",KeyProbe.as_view()))
