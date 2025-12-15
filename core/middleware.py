from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from .jwt_utils import decode_jwt
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


class JWTAuthMiddleware(MiddlewareMixin):
    """
    Simple middleware that, when a valid Bearer token is present in Authorization header,
    sets request.user to the corresponding User. Otherwise leaves request.user as-is.
    This is intentionally minimal and designed for API views in this backend project.
    """

    def process_request(self, request):
        # If already authenticated (session admin), keep it
        if getattr(request, "user", None) and request.user.is_authenticated:
            return

        auth = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth or not auth.startswith("Bearer "):
            return

        token = auth.split(" ", 1)[1].strip()
        if not token:
            return
        try:
            payload = decode_jwt(token)
            user_id = payload.get("user_id")
            if user_id:
                user = User.objects.filter(pk=user_id).first()
                if user:
                    request.user = user
                else:
                    request.user = AnonymousUser()
        except Exception as exc:
            # token invalid or expired: leave as anonymous
            logger.debug("JWT decode error: %s", exc)
            request.user = AnonymousUser()
