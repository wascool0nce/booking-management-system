from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import UUID, uuid4

import jwt
from pwdlib import PasswordHash

from .config import settings

password_hasher = PasswordHash.recommended()


def password_version(password_hash: str) -> str:
    # После смены пароля старые токены перестают подходить.
    return sha256(password_hash.encode()).hexdigest()


def create_token(user_id: UUID, password_hash: str, kind: str, lifetime: timedelta) -> str:
    payload = {
        "sub": str(user_id),
        "type": kind,
        "exp": datetime.now(timezone.utc) + lifetime,
        "jti": str(uuid4()),
        "version": password_version(password_hash),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_token(token: str, kind: str) -> tuple[UUID, str]:
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=["HS256"],
        options={"require": ["exp", "sub", "type", "version"]},
    )
    if payload["type"] != kind:
        raise jwt.InvalidTokenError()
    return UUID(payload["sub"]), payload["version"]
