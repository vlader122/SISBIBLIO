"""Schemas Pydantic de la capa interfaces (DTOs HTTP)."""
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from src.domain.entities import Role, User, UserType


class UserCreate(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    id_number: str = Field(min_length=1)
    user_type: UserType
    role: Role
    password: str = Field(min_length=6)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    id_number: str
    user_type: UserType
    role: Role
    active: bool


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        id_number=user.id_number,
        user_type=user.user_type,
        role=user.role,
        active=user.active,
    )
