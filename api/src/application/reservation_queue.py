"""Asignación de ejemplares liberados a la cola de reservas (FIFO).

Sin dependencia de otros casos de uso: lo consumen circulation (devolución)
y reservations (caducidad, cancelación).
"""
from datetime import datetime, timedelta

from src.application.ports import CopyRepository, ReservationRepository, SettingsRepository
from src.domain.entities import CopyStatus

DEFAULT_PICKUP_DAYS = 3


def pickup_days(settings: SettingsRepository) -> int:
    try:
        return int(settings.get("pickup_days", str(DEFAULT_PICKUP_DAYS)))
    except ValueError:
        return DEFAULT_PICKUP_DAYS


def assign_next_ready(*, reservations: ReservationRepository, copies: CopyRepository,
                      settings: SettingsRepository, work_id: int,
                      released_copy_id: int, now: datetime | None = None) -> None:
    """Asigna el ejemplar liberado a la reserva más antigua (pasa a "lista
    para recoger" con fecha límite) o lo devuelve a disponible si no hay cola."""
    now = now or datetime.now()
    copy = copies.get_by_id(released_copy_id)
    if copy is None:
        return
    pending = reservations.list_pending_by_work_fifo(work_id)
    if pending:
        next_up = pending[0]
        next_up.status = type(next_up.status).READY
        next_up.copy_id = copy.id
        next_up.ready_until = now + timedelta(days=pickup_days(settings))
        reservations.save(next_up)
        copy.status = CopyStatus.RESERVED
        copies.save(copy)
    else:
        copy.release(has_pending_reservation=False)
        copies.save(copy)
