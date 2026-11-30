"""Capa infrastructure: conexión a la base de datos (SQLAlchemy)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.infrastructure.config import settings


class Base(DeclarativeBase):
    """Base de todos los modelos ORM de la capa infrastructure."""


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Session:
    """Dependencia FastAPI: una sesión por request (cierra al terminar)."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
