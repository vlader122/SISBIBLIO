"""Endpoints de reservas (capa interfaces)."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.application.reservation_use_cases import (
    CancelReservation,
    ExpireReservations,
    PickupReservation,
    ReserveWork,
)
from src.domain.entities import User
from src.infrastructure.catalog_repositories import SqlCopyRepository, SqlWorkRepository
from src.infrastructure.database import get_session
from src.infrastructure.loan_repository import SqlLoanLimitsRepository, SqlLoanRepository
from src.infrastructure.reservation_repository import SqlReservationRepository
from src.infrastructure.settings_repository import SqlSettingsRepository
from src.infrastructure.user_repository import SqlUserRepository
from src.interfaces.auth import get_current_user, require_bibliotecario
from src.interfaces.schemas_reservations import ReservationOut

router = APIRouter(prefix="/api", tags=["reservations"])


def _out(reservation, work_title: str | None = None) -> ReservationOut:
    return ReservationOut(
        id=reservation.id,
        work_id=reservation.work_id,
        work_title=work_title,
        status=reservation.status,
        created_at=reservation.created_at,
        ready_until=reservation.ready_until,
        copy_id=reservation.copy_id,
    )


@router.post("/works/{work_id}/reserve", response_model=ReservationOut,
             status_code=status.HTTP_201_CREATED)
def reserve(
    work_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ReservationOut:
    reservation = ReserveWork(
        works=SqlWorkRepository(session),
        copies=SqlCopyRepository(session),
        reservations=SqlReservationRepository(session),
        users=SqlUserRepository(session),
    ).execute(user_id=user.id, work_id=work_id)
    return _out(reservation)


@router.get("/reservations", response_model=list[ReservationOut])
def my_reservations(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[ReservationOut]:
    # Barrido de caducidad al consultar el portal (sin cron en el MVP)
    settings = SqlSettingsRepository(session)
    ExpireReservations(
        reservations=SqlReservationRepository(session),
        copies=SqlCopyRepository(session),
        settings=settings,
    ).execute()
    works = SqlWorkRepository(session)
    result = []
    for r in SqlReservationRepository(session).list_by_user(user.id):
        work = works.get_by_id(r.work_id)
        result.append(_out(r, work.title if work else None))
    return result


@router.post("/reservations/{reservation_id}/cancel", response_model=ReservationOut)
def cancel(
    reservation_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ReservationOut:
    reservation = CancelReservation(
        reservations=SqlReservationRepository(session),
        copies=SqlCopyRepository(session),
        settings=SqlSettingsRepository(session),
    ).execute(user_id=user.id, reservation_id=reservation_id)
    return _out(reservation)


@router.post("/reservations/{reservation_id}/pickup", response_model=ReservationOut)
def pickup(
    reservation_id: int,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> ReservationOut:
    _, reservation = PickupReservation(
        reservations=SqlReservationRepository(session),
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        users=SqlUserRepository(session),
        limits=SqlLoanLimitsRepository(session),
    ).execute(reservation_id=reservation_id)
    return _out(reservation)
