"""Casos de uso de reports (capa application).

Los reportes son operaciones de solo lectura: el bibliotecario consulta
y el caso de uso arma las filas enriquecidas (préstamo + ejemplar +
obra + usuario) a partir de los repositorios.
"""
from dataclasses import dataclass
from datetime import datetime

from src.application.ports import (
    CopyRepository,
    LoanRepository,
    UserRepository,
    WorkRepository,
)
from src.domain.entities import User, Work
from src.domain.errors import ValidationError


@dataclass
class ActiveLoanRow:
    """Fila de reporte: préstamo activo con datos de ejemplar, obra y usuario."""
    loan_id: int
    copy_id: int
    inventory_code: str
    work_id: int
    work_title: str
    user_id: int
    user_name: str
    loaned_at: datetime
    due_at: datetime
    overdue: bool = False


class _ActiveLoansBase:
    def __init__(self, loans: LoanRepository, copies: CopyRepository,
                 works: WorkRepository, users: UserRepository) -> None:
        self._loans = loans
        self._copies = copies
        self._works = works
        self._users = users

    def _row(self, loan, now: datetime) -> ActiveLoanRow:
        copy = self._copies.get_by_id(loan.copy_id)
        work = self._works.get_by_id(copy.work_id)
        user = self._users.get_by_id(loan.user_id)
        return ActiveLoanRow(
            loan_id=loan.id,
            copy_id=loan.copy_id,
            inventory_code=copy.inventory_code,
            work_id=work.id,
            work_title=work.title,
            user_id=user.id,
            user_name=user.name,
            loaned_at=loan.loaned_at,
            due_at=loan.due_at,
            overdue=loan.due_at < now,
        )

    def _active_rows(self, *, user_id: int | None = None,
                     due_before: datetime | None = None,
                     now: datetime) -> list[ActiveLoanRow]:
        loans = self._loans.list_active(user_id=user_id, due_before=due_before)
        return [self._row(loan, now) for loan in loans]


class ActiveLoansReport(_ActiveLoansBase):
    """Préstamos activos con ejemplar, usuario y vencimiento (spec reports)."""

    def execute(self, *, user_id: int | None = None,
                due_before: datetime | None = None,
                now: datetime | None = None) -> list[ActiveLoanRow]:
        now = now or datetime.now()
        return self._active_rows(user_id=user_id, due_before=due_before, now=now)


class DueDatesReport(_ActiveLoansBase):
    """Separa los préstamos ya vencidos de los que vencen dentro del rango."""

    def execute(self, *, end: datetime, now: datetime | None = None
                ) -> tuple[list[ActiveLoanRow], list[ActiveLoanRow]]:
        now = now or datetime.now()
        overdue = [r for r in self._active_rows(due_before=now, now=now)
                   if r.overdue]
        upcoming = [r for r in self._active_rows(due_before=end, now=now)
                    if not r.overdue]
        return overdue, upcoming


class MostLoanedReport:
    """Obras más prestadas en un rango de fechas, de mayor a menor."""

    def __init__(self, loans: LoanRepository, copies: CopyRepository,
                 works: WorkRepository) -> None:
        self._loans = loans
        self._copies = copies
        self._works = works

    def execute(self, *, start: datetime, end: datetime
                ) -> list[tuple[Work, int]]:
        if end < start:
            raise ValidationError("El rango de fechas es inválido: inicio posterior al fin")
        counts: dict[int, int] = {}
        for loan in self._loans.list_between(start, end):
            copy = self._copies.get_by_id(loan.copy_id)
            counts[copy.work_id] = counts.get(copy.work_id, 0) + 1
        ranked: list[tuple[Work, int]] = []
        for work_id, count in counts.items():
            work = self._works.get_by_id(work_id)
            ranked.append((work, count))
        return sorted(ranked, key=lambda pair: (-pair[1], pair[0].title))


class UsersWithOverdueReport(_ActiveLoansBase):
    """Usuarios con préstamos vencidos y su cantidad."""

    def execute(self, *, now: datetime | None = None
                ) -> list[tuple[User, int]]:
        now = now or datetime.now()
        counts: dict[int, int] = {}
        for row in self._active_rows(now=now):
            if row.overdue:
                counts[row.user_id] = counts.get(row.user_id, 0) + 1
        ranked = [
            (self._users.get_by_id(user_id), count)
            for user_id, count in counts.items()
        ]
        return sorted(ranked, key=lambda pair: (-pair[1], pair[0].name))
