"""Configuración de la aplicación (capa infrastructure)."""
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("SISBIBLIO_DATABASE_URL", "sqlite:///./sisbiblio.db")
    jwt_secret: str = os.getenv("SISBIBLIO_JWT_SECRET", "dev-secret-change-me-32-bytes-minimum!")
    jwt_expires_minutes: int = int(os.getenv("SISBIBLIO_JWT_MINUTES", "480"))


settings = Settings()
