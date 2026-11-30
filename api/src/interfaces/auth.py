"""Dependencias de autenticación y autorización (capa interfaces)."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.domain.entities import Role, User
from src.infrastructure.database import get_session
from src.infrastructure.security import JwtTokenIssuer
from src.infrastructure.user_repository import SqlUserRepository

_bearer = HTTPBearer(auto_error=False)
_issuer = JwtTokenIssuer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: Session = Depends(get_session),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere iniciar sesión",
        )
    try:
        payload = _issuer.decode(credentials.credentials)
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión inválida o expirada",
        ) from None
    user = SqlUserRepository(session).get_by_id(user_id)
    if user is None or not user.active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión inválida o expirada",
        )
    return user


def require_role(role: Role):
    """Devuelve una dependencia que exige un rol específico."""

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta operación",
            )
        return user

    return dependency


require_bibliotecario = require_role(Role.BIBLIOTECARIO)
