"""Implementaciones técnicas de los puertos de seguridad (hash + JWT)."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt

from src.domain.entities import User
from src.infrastructure.config import settings

_PBKDF2_ITERATIONS = 390_000


class Pbkdf2PasswordHasher:
    """Hash de contraseñas con PBKDF2-HMAC-SHA256 (stdlib, sin dependencias)."""

    def hash(self, password: str) -> str:
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERATIONS)
        return f"pbkdf2${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            _, iterations, salt_hex, digest_hex = password_hash.split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
            )
            return hmac.compare_digest(digest.hex(), digest_hex)
        except (ValueError, TypeError):
            return False


class JwtTokenIssuer:
    """Emite tokens JWT firmados con el secreto de configuración."""

    def issue(self, user: User) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user.id),
            "role": str(user.role),
            "iat": now,
            "exp": now + timedelta(minutes=settings.jwt_expires_minutes),
        }
        return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")

    def decode(self, token: str) -> dict:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
