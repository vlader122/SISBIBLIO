"""Repositorio de préstamos y límites (infraestructura -> dominio)."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.entities import Loan
from src.domain.errors import NotFoundError
from src.infrastructure.models import LoanLimitModel, LoanModel

# Valores por defecto si la tabla no tiene fila para el tipo de usuario
DEFAULT_LOAN_LIMITS: dict[str, tuple[int, int, int]] = {
    "alumno": (3, 2, 14),
    "docente": (5, 3, 30),
    "staff": (4, 2, 21),
}


def _to_domain(row: LoanModel) -> Loan:
    return Loan(
        id=row.id,
        copy_id=row.copy_id,
        user_id=row.user_id,
        loaned_at=row.loaned_at,
        due_at=row.due_at,
        returned_at=row.returned_at,
        renewals_count=row.renewals_count,
    )


class SqlLoanRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, loan: Loan) -> Loan:
        row = LoanModel(
            copy_id=loan.copy_id,
            user_id=loan.user_id,
            loaned_at=loan.loaned_at,
            due_at=loan.due_at,
            returned_at=loan.returned_at,
            renewals_count=loan.renewals_count,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_domain(row)

    def get_by_id(self, loan_id: int) -> Loan | None:
        row = self._session.get(LoanModel, loan_id)
        return _to_domain(row) if row else None

    def save(self, loan: Loan) -> Loan:
        row = self._session.get(LoanModel, loan.id)
        if row is None:
            return self.add(loan)
        row.due_at = loan.due_at
        row.returned_at = loan.returned_at
        row.renewals_count = loan.renewals_count
        self._session.commit()
        return _to_domain(row)

    def count_active_by_user(self, user_id: int) -> int:
        return len(self.list_active(user_id=user_id))

    def has_overdue_by_user(self, user_id: int, now: datetime) -> bool:
        return any(
            loan.due_at < now for loan in self.list_active(user_id=user_id)
        )

    def list_active(self, *, user_id: int | None = None,
                    due_before: datetime | None = None) -> list[Loan]:
        stmt = select(LoanModel).where(LoanModel.returned_at.is_(None))
        if user_id is not None:
            stmt = stmt.where(LoanModel.user_id == user_id)
        if due_before is not None:
            stmt = stmt.where(LoanModel.due_at <= due_before)
        rows = self._session.execute(stmt.order_by(LoanModel.due_at)).scalars().all()
        return [_to_domain(r) for r in rows]

    def list_by_work_active(self, work_id: int) -> list[Loan]:
        from src.infrastructure.models import CopyModel
        from sqlalchemy import select as sa_select

        copy_ids = sa_select(CopyModel.id).where(CopyModel.work_id == work_id)
        rows = self._session.execute(
            select(LoanModel).where(
                LoanModel.copy_id.in_(copy_ids),
                LoanModel.returned_at.is_(None),
            )
        ).scalars().all()
        return [_to_domain(r) for r in rows]

    def list_between(self, start: datetime, end: datetime) -> list[Loan]:
        rows = self._session.execute(
            select(LoanModel)
            .where(LoanModel.loaned_at >= start, LoanModel.loaned_at <= end)
            .order_by(LoanModel.loaned_at)
        ).scalars().all()
        return [_to_domain(r) for r in rows]


class SqlLoanLimitsRepository:
    """Lee los límites de la tabla configurable `loan_limits`."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_for_user_type(self, user_type: str) -> tuple[int, int, int]:
        row = self._session.get(LoanLimitModel, user_type)
        if row is None:
            return DEFAULT_LOAN_LIMITS.get(user_type, DEFAULT_LOAN_LIMITS["alumno"])
        return row.max_loans, row.max_renewals, row.loan_days
