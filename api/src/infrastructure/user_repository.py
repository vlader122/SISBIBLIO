"""Repositorio de usuarios (infraestructura -> dominio)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.entities import Role, User, UserType
from src.infrastructure.models import UserModel


def _to_domain(row: UserModel) -> User:
    return User(
        id=row.id,
        name=row.name,
        email=row.email,
        id_number=row.id_number,
        user_type=UserType(row.user_type),
        role=Role(row.role),
        password_hash=row.password_hash,
        active=row.active,
    )


def _to_model(user: User) -> UserModel:
    return UserModel(
        id=user.id,
        name=user.name,
        email=user.email,
        id_number=user.id_number,
        user_type=str(user.user_type),
        role=str(user.role),
        password_hash=user.password_hash,
        active=user.active,
    )


class SqlUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> User:
        row = _to_model(user)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_domain(row)

    def get_by_id(self, user_id: int) -> User | None:
        row = self._session.get(UserModel, user_id)
        return _to_domain(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        row = self._session.execute(
            select(UserModel).where(UserModel.email == email)
        ).scalar_one_or_none()
        return _to_domain(row) if row else None

    def list_all(self) -> list[User]:
        rows = self._session.execute(
            select(UserModel).order_by(UserModel.name)
        ).scalars().all()
        return [_to_domain(r) for r in rows]

    def save(self, user: User) -> User:
        row = self._session.get(UserModel, user.id)
        if row is None:
            return self.add(user)
        row.name = user.name
        row.email = user.email
        row.id_number = user.id_number
        row.user_type = str(user.user_type)
        row.role = str(user.role)
        row.password_hash = user.password_hash
        row.active = user.active
        self._session.commit()
        return _to_domain(row)
