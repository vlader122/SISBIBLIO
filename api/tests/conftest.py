"""Fixtures de prueba: BD en memoria + cliente HTTP con sesión sobrescrita."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.domain.entities import Role, User, UserType
from src.infrastructure.database import Base, get_session
from src.infrastructure.security import Pbkdf2PasswordHasher
from src.infrastructure.user_repository import SqlUserRepository
from src.interfaces.main import app

_hasher = Pbkdf2PasswordHasher()


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    db = factory()
    yield db
    db.close()


@pytest.fixture()
def client(session):
    def override():
        yield session

    app.dependency_overrides[get_session] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def make_user(session, *, email: str = "biblio@uni.edu", password: str = "secret123",
              role: Role = Role.BIBLIOTECARIO, user_type: UserType = UserType.STAFF,
              active: bool = True) -> User:
    """Crea un usuario directamente en la BD (sin pasar por HTTP)."""
    user = User(
        name="Test User",
        email=email,
        id_number="123",
        user_type=user_type,
        role=role,
        password_hash=_hasher.hash(password),
        active=active,
    )
    return SqlUserRepository(session).add(user)


def login_token(client, email: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
