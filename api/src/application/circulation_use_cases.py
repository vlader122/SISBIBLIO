"""Casos de uso de circulation (capa application)."""
from datetime import datetime, timedelta

from src.application.ports import (
    CopyRepository,
    LoanLimitsRepository,
    LoanRepository,
    ReservationRepository,
    UserRepository,
)
from src.domain.entities import Copy, CopyStatus, Loan, User
from src.domain.errors import (
    CopyNotAvailableError,
    LoanLimitReachedError,
    NotFoundError,
    OverdueLoansError,
    PendingReservationsError,
    PermissionDeniedError,
    RenewalLimitReachedError,
)


class LendCopy:
    def __init__(self, *, loans: LoanRepository, copies: CopyRepository,
                 users: UserRepository, limits: LoanLimitsRepository,
                 now: datetime | None = None) -> None:
        self._loans = loans
        self._copies = copies
        self._users = users
        self._limits = limits
        self._now = now or datetime.now()

    def execute(self, *, copy_id: int, user_id: int,
                allow_reserved: bool = False) -> Loan:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("Usuario no encontrado")
        if not user.active:
            raise PermissionDeniedError("La cuenta está desactivada")

        copy = self._copies.lock_by_id(copy_id)
        if copy.status not in (CopyStatus.AVAILABLE, CopyStatus.RESERVED) or (
            copy.status == CopyStatus.RESERVED and not allow_reserved
        ):
            raise CopyNotAvailableError("El ejemplar no está disponible")

        if self._loans.has_overdue_by_user(user_id, self._now):
            raise OverdueLoansError("Hay material pendiente por devolver")

        max_loans, _, loan_days = self._limits.get_for_user_type(str(user.user_type))
        if self._loans.count_active_by_user(user_id) >= max_loans:
            raise LoanLimitReachedError("Se alcanzó el límite de préstamos")

        copy.lend(allow_reserved=allow_reserved)
        self._copies.save(copy)
        return self._loans.add(
            Loan(
                copy_id=copy.id,
                user_id=user_id,
                loaned_at=self._now,
                due_at=self._now + timedelta(days=loan_days),
            )
        )


class ReturnCopy:
    def __init__(self, *, loans: LoanRepository, copies: CopyRepository,
                 reservations: ReservationRepository,
                 settings, now: datetime | None = None) -> None:
        self._loans = loans
        self._copies = copies
        self._reservations = reservations
        self._settings = settings
        self._now = now or datetime.now()

    def execute(self, *, loan_id: int) -> Loan:
        from src.application.reservation_queue import assign_next_ready

        loan = self._loans.get_by_id(loan_id)
        if loan is None:
            raise NotFoundError("Préstamo no encontrado")
        if not loan.is_active:
            raise NotFoundError("El préstamo ya fue devuelto")

        copy = self._copies.lock_by_id(loan.copy_id)
        # Si hay cola de reservas: el ejemplar queda apartado para la más
        # antigua ("lista para recoger"); si no, vuelve a disponible.
        assign_next_ready(
            reservations=self._reservations, copies=self._copies,
            settings=self._settings, work_id=copy.work_id,
            released_copy_id=copy.id, now=self._now,
        )

        loan.returned_at = self._now
        return self._loans.save(loan)


class RenewLoan:
    def __init__(self, *, loans: LoanRepository, copies: CopyRepository,
                 reservations: ReservationRepository,
                 limits: LoanLimitsRepository, users: UserRepository,
                 now: datetime | None = None) -> None:
        self._loans = loans
        self._copies = copies
        self._reservations = reservations
        self._limits = limits
        self._users = users
        self._now = now or datetime.now()

    def execute(self, *, loan_id: int) -> Loan:
        loan = self._loans.get_by_id(loan_id)
        if loan is None:
            raise NotFoundError("Préstamo no encontrado")
        if not loan.is_active:
            raise NotFoundError("El préstamo ya fue devuelto")

        copy = self._copies.get_by_id(loan.copy_id)
        if copy is None:
            raise NotFoundError("Ejemplar no encontrado")

        if self._reservations.any_pending_for_work(copy.work_id):
            raise PendingReservationsError(
                "La obra tiene reservas pendientes en cola"
            )

        user = self._users.get_by_id(loan.user_id)
        _, max_renewals, loan_days = self._limits.get_for_user_type(
            str(user.user_type)
        )
        if loan.renewals_count >= max_renewals:
            raise RenewalLimitReachedError("Se alcanzó el máximo de renovaciones")

        loan.renewals_count += 1
        loan.due_at = self._now + timedelta(days=loan_days)
        return self._loans.save(loan)
