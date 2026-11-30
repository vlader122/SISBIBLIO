"""Schemas de reservas (capa interfaces)."""
from datetime import datetime

from pydantic import BaseModel

from src.domain.entities import ReservationStatus


class ReservationOut(BaseModel):
    id: int
    work_id: int
    work_title: str | None = None
    status: ReservationStatus
    created_at: datetime | None
    ready_until: datetime | None
    copy_id: int | None
