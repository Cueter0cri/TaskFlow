from datetime import UTC, datetime, timedelta
from hashlib import sha256
from hmac import compare_digest
from secrets import token_urlsafe

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from app.config import settings
from app.models import User

hasher = PasswordHasher()
dummy_hash = hasher.hash(token_urlsafe(32))


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerificationError:
        return False


def password_version(user: User) -> str:
    return sha256(user.password_hash.encode()).hexdigest()


def create_token(user: User) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user.id),
            "iat": now,
            "exp": now + timedelta(minutes=settings.token_minutes),
            "ver": password_version(user),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        options={"require": ["sub", "iat", "exp", "ver"]},
    )


def token_matches_user(claims: dict, user: User) -> bool:
    version = claims["ver"]
    return isinstance(version, str) and version.isascii() and compare_digest(version, password_version(user))
