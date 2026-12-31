from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"status": "ok", "service": "clearhaul-backend"})


urlpatterns = [
    path("", health),
    path("api/", include("routing.urls")),
]
