"""Endpoints de usuarios y autenticación (capa interfaces)."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.application.user_use_cases import (
    DeactivateUser,
    ListUsers,
    LoginUser,
    RegisterUser,
)
from src.domain.entities import User
from src.infrastructure.database import get_session
from src.infrastructure.security import JwtTokenIssuer, Pbkdf2PasswordHasher
from src.infrastructure.user_repository import SqlUserRepository
from src.interfaces.auth import get_current_user, require_bibliotecario
from src.interfaces.schemas import LoginRequest, TokenResponse, UserCreate, UserOut, user_out

router = APIRouter(tags=["users"])

_hasher = Pbkdf2PasswordHasher()
_tokens = JwtTokenIssuer()


@router.post("/auth/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(body: LoginRequest, session: Session = Depends(get_session)) -> TokenResponse:
    token, user = LoginUser(SqlUserRepository(session), _hasher, _tokens).execute(
        email=body.email, password=body.password
    )
    return TokenResponse(access_token=token, user=user_out(user))


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreate,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> UserOut:
    user = RegisterUser(SqlUserRepository(session), _hasher).execute(
        name=body.name,
        email=body.email,
        id_number=body.id_number,
        user_type=body.user_type,
        role=body.role,
        password=body.password,
    )
    return user_out(user)


@router.get("/users", response_model=list[UserOut])
def list_users(
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> list[UserOut]:
    return [user_out(user) for user in ListUsers(SqlUserRepository(session)).execute()]


@router.get("/users/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return user_out(user)


@router.post("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate(
    user_id: int,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> UserOut:
    user = DeactivateUser(SqlUserRepository(session)).execute(user_id=user_id)
    return user_out(user)
