"""Casos de uso de reservations (capa application)."""
from datetime import datetime

from src.application.ports import (
    CopyRepository,
    LoanLimitsRepository,
    LoanRepository,
    ReservationRepository,
    SettingsRepository,
    UserRepository,
    WorkRepository,
)
from src.application.reservation_queue import assign_next_ready
from src.domain.entities import Reservation, ReservationStatus
from src.domain.errors import (
    DuplicateReservationError,
    NotFoundError,
    PermissionDeniedError,
    ReservationNotReadyError,
    ValidationError,
    WorkHasAvailableCopiesError,
)


class ReserveWork:
    """Reservar una obra cuando no hay copias disponibles (cola FIFO)."""

    def __init__(self, *, works: WorkRepository, copies: CopyRepository,
                 reservations: ReservationRepository, users: UserRepository,
                 now: datetime | None = None) -> None:
        self._works = works
        self._copies = copies
        self._reservations = reservations
        self._users = users
        self._now = now or datetime.now()

    def execute(self, *, user_id: int, work_id: int) -> Reservation:
        user = self._users.get_by_id(user_id)
        if user is None or not user.active:
            raise PermissionDeniedError("Se requiere iniciar sesión")
        if self._works.get_by_id(work_id) is None:
            raise NotFoundError("Obra no encontrada")
        if self._copies.any_available(work_id):
            raise WorkHasAvailableCopiesError(
                "Hay material disponible: no es necesario reservar"
            )
        if self._reservations.get_active_by_user_and_work(user_id, work_id):
            raise DuplicateReservationError(
                "Ya tienes una reserva para esa obra"
            )
        return self._reservations.add(
            Reservation(work_id=work_id, user_id=user_id, created_at=self._now)
        )


class PickupReservation:
    """Recoger el ejemplar apartado: completa la reserva y crea el préstamo."""

    def __init__(self, *, reservations: ReservationRepository,
                 loans: LoanRepository, copies: CopyRepository,
                 users: UserRepository, limits: LoanLimitsRepository,
                 now: datetime | None = None) -> None:
        self._reservations = reservations
        self._loans = loans
        self._copies = copies
        self._users = users
        self._limits = limits
        self._now = now or datetime.now()

    def execute(self, *, reservation_id: int):
        reservation = self._reservations.get_by_id(reservation_id)
        if reservation is None:
            raise NotFoundError("Reserva no encontrada")
        if reservation.status != ReservationStatus.READY:
            raise ReservationNotReadyError(
                "La reserva no está lista para recoger"
            )

        # Mismas reglas que un préstamo normal (límites, vencidos, cuenta activa)
        from src.application.circulation_use_cases import LendCopy
        loan = LendCopy(
            loans=self._loans, copies=self._copies, users=self._users,
            limits=self._limits, now=self._now,
        ).execute(copy_id=reservation.copy_id, user_id=reservation.user_id,
                  allow_reserved=True)

        reservation.status = ReservationStatus.COMPLETED
        self._reservations.save(reservation)
        return loan, reservation


class ExpireReservations:
    """Caduca reservas no recogidas a tiempo y reasigna a la siguiente de la cola."""

    def __init__(self, *, reservations: ReservationRepository,
                 copies: CopyRepository, settings: SettingsRepository,
                 now: datetime | None = None) -> None:
        self._reservations = reservations
        self._copies = copies
        self._settings = settings
        self._now = now or datetime.now()

    def execute(self) -> int:
        """Sweep de caducidad; devuelve cuántas reservas caducaron."""
        expired = 0
        for reservation in self._reservations.list_ready_overdue(self._now):
            reservation.status = ReservationStatus.EXPIRED
            self._reservations.save(reservation)
            expired += 1
            if reservation.copy_id is not None:
                assign_next_ready(
                    reservations=self._reservations, copies=self._copies,
                    settings=self._settings, work_id=reservation.work_id,
                    released_copy_id=reservation.copy_id, now=self._now,
                )
        return expired


class CancelReservation:
    """Cancela la reserva propia; libera o reasigna el ejemplar apartado."""

    def __init__(self, *, reservations: ReservationRepository,
                 copies: CopyRepository, settings: SettingsRepository,
                 now: datetime | None = None) -> None:
        self._reservations = reservations
        self._copies = copies
        self._settings = settings
        self._now = now or datetime.now()

    def execute(self, *, user_id: int, reservation_id: int) -> Reservation:
        reservation = self._reservations.get_by_id(reservation_id)
        if reservation is None:
            raise NotFoundError("Reserva no encontrada")
        if reservation.user_id != user_id:
            raise PermissionDeniedError(
                "Solo puedes cancelar tus propias reservas"
            )
        if reservation.status not in (
            ReservationStatus.PENDING, ReservationStatus.READY
        ):
            raise ValidationError(
                "Solo se pueden cancelar reservas pendientes o listas"
            )

        had_copy = reservation.status == ReservationStatus.READY
        reservation.status = ReservationStatus.CANCELED
        self._reservations.save(reservation)

        if had_copy and reservation.copy_id is not None:
            assign_next_ready(
                reservations=self._reservations, copies=self._copies,
                settings=self._settings, work_id=reservation.work_id,
                released_copy_id=reservation.copy_id, now=self._now,
            )
        return reservation

