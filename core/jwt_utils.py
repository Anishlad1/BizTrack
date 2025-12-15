import jwt
from datetime import datetime, timedelta
from django.conf import settings


def create_jwt_for_user(user):
    """
    Create a JWT token for a Django user instance.
    Payload contains user_id and username and expiry (exp).
    """
    now = datetime.utcnow()
    payload = {
        "user_id": user.pk,
        "username": user.get_username(),
        "iat": now,
        "exp": now + timedelta(seconds=settings.JWT_EXP_DELTA_SECONDS),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    # PyJWT >=2 returns str; ensure string
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token


def decode_jwt(token):
    """
    Decode and validate JWT token.
    Raises jwt.ExpiredSignatureError or jwt.InvalidTokenError on failure.
    Returns payload dict on success.
    """
    payload = jwt.decode(
        token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
    )
    return payload
