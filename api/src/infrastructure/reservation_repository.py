"""Repositorio de reservas (infraestructura -> dominio)."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.entities import Reservation, ReservationStatus
from src.infrastructure.models import ReservationModel


def _to_domain(row: ReservationModel) -> Reservation:
    return Reservation(
        id=row.id,
        work_id=row.work_id,
        user_id=row.user_id,
        copy_id=row.copy_id,
        status=ReservationStatus(row.status),
        created_at=row.created_at,
        ready_until=row.ready_until,
    )


class SqlReservationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, reservation: Reservation) -> Reservation:
        row = ReservationModel(
            work_id=reservation.work_id,
            user_id=reservation.user_id,
            copy_id=reservation.copy_id,
            status=str(reservation.status),
            created_at=reservation.created_at or datetime.now(),
            ready_until=reservation.ready_until,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_domain(row)

    def get_by_id(self, reservation_id: int) -> Reservation | None:
        row = self._session.get(ReservationModel, reservation_id)
        return _to_domain(row) if row else None

    def save(self, reservation: Reservation) -> Reservation:
        row = self._session.get(ReservationModel, reservation.id)
        if row is None:
            return self.add(reservation)
        row.copy_id = reservation.copy_id
        row.status = str(reservation.status)
        row.ready_until = reservation.ready_until
        self._session.commit()
        return _to_domain(row)

    def get_active_by_user_and_work(self, user_id: int, work_id: int) -> Reservation | None:
        row = self._session.execute(
            select(ReservationModel).where(
                ReservationModel.user_id == user_id,
                ReservationModel.work_id == work_id,
                ReservationModel.status.in_(["pending", "ready"]),
            )
        ).scalar_one_or_none()
        return _to_domain(row) if row else None

    def list_pending_by_work_fifo(self, work_id: int) -> list[Reservation]:
        rows = self._session.execute(
            select(ReservationModel).where(
                ReservationModel.work_id == work_id,
                ReservationModel.status == "pending",
            ).order_by(ReservationModel.created_at, ReservationModel.id)
        ).scalars().all()
        return [_to_domain(r) for r in rows]

    def list_by_user(self, user_id: int) -> list[Reservation]:
        rows = self._session.execute(
            select(ReservationModel).where(ReservationModel.user_id == user_id)
            .order_by(ReservationModel.created_at.desc())
        ).scalars().all()
        return [_to_domain(r) for r in rows]

    def any_pending_for_work(self, work_id: int) -> bool:
        return self._session.execute(
            select(ReservationModel.id).where(
                ReservationModel.work_id == work_id,
                ReservationModel.status == "pending",
            ).limit(1)
        ).first() is not None

    def list_ready_overdue(self, now: datetime) -> list[Reservation]:
        rows = self._session.execute(
            select(ReservationModel).where(
                ReservationModel.status == "ready",
                ReservationModel.ready_until.is_not(None),
                ReservationModel.ready_until < now,
            )
        ).scalars().all()
        return [_to_domain(r) for r in rows]
