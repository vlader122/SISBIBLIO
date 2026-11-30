"""Repositorio de configuración de la aplicación (tabla app_settings)."""
from sqlalchemy.orm import Session

from src.infrastructure.models import AppSettingModel

DEFAULTS = {
    "pickup_days": "3",  # ventana de recogida (días) por defecto
}


class SqlSettingsRepository:
    """Lee valores configurables de la tabla `app_settings` (sin constantes en código)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, key: str, default: str) -> str:
        row = self._session.get(AppSettingModel, key)
        if row is None:
            return DEFAULTS.get(key, default)
        return row.value

    def set(self, key: str, value: str) -> None:
        row = self._session.get(AppSettingModel, key)
        if row is None:
            self._session.add(AppSettingModel(key=key, value=value))
        else:
            row.value = value
        self._session.commit()
