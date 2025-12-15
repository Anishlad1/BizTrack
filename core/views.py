import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth import authenticate
from .jwt_utils import create_jwt_for_user
from django.utils import timezone


@require_POST
def token_obtain_view(request):
    """
    POST /auth/token/
    Body (JSON): {"username": "...", "password": "..."}
    Response: {"access": "<jwt-token>"}
    """
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "invalid JSON body"}, status=400)

    username = payload.get("username")
    password = payload.get("password")
    if not username or not password:
        return JsonResponse({"error": "username and password required"}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"error": "invalid credentials"}, status=401)

    token = create_jwt_for_user(user)
    return JsonResponse({"access": token})


@require_GET
def health(request):
    """Simple health endpoint returning current server time and status."""
    now = timezone.now()
    return JsonResponse({"status": "ok", "time": now.isoformat()})
