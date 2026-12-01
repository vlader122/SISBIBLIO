"""Endpoints de reportes (capa interfaces) — solo rol bibliotecario."""
from datetime import date, datetime, time

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.application.report_use_cases import (
    ActiveLoansReport,
    DueDatesReport,
    MostLoanedReport,
    UsersWithOverdueReport,
)
from src.domain.entities import User
from src.infrastructure.catalog_repositories import SqlCopyRepository, SqlWorkRepository
from src.infrastructure.database import get_session
from src.infrastructure.loan_repository import SqlLoanRepository
from src.infrastructure.user_repository import SqlUserRepository
from src.interfaces.auth import require_bibliotecario
from src.interfaces.schemas_reports import (
    ActiveLoanOut,
    DueDatesOut,
    MostLoanedOut,
    OverdueUserOut,
    active_loan_out,
)

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/active-loans", response_model=list[ActiveLoanOut])
def active_loans(
    user_id: int | None = Query(default=None),
    due_before: datetime | None = Query(default=None),
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> list[ActiveLoanOut]:
    rows = ActiveLoansReport(
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        works=SqlWorkRepository(session),
        users=SqlUserRepository(session),
    ).execute(user_id=user_id, due_before=due_before)
    return [active_loan_out(row) for row in rows]


@router.get("/due-dates", response_model=DueDatesOut)
def due_dates(
    end: date = Query(..., description="Fin del rango de próximos vencimientos"),
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> DueDatesOut:
    overdue, upcoming = DueDatesReport(
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        works=SqlWorkRepository(session),
        users=SqlUserRepository(session),
    ).execute(end=datetime.combine(end, time.max))
    return DueDatesOut(
        overdue=[active_loan_out(row) for row in overdue],
        upcoming=[active_loan_out(row) for row in upcoming],
    )


@router.get("/most-loaned", response_model=list[MostLoanedOut])
def most_loaned(
    start: date = Query(...),
    end: date = Query(...),
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> list[MostLoanedOut]:
    ranked = MostLoanedReport(
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        works=SqlWorkRepository(session),
    ).execute(
        start=datetime.combine(start, time.min),
        end=datetime.combine(end, time.max),
    )
    return [
        MostLoanedOut(work_id=work.id, title=work.title, author=work.author,
                      loan_count=count)
        for work, count in ranked
    ]


@router.get("/overdue-users", response_model=list[OverdueUserOut])
def overdue_users(
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> list[OverdueUserOut]:
    ranked = UsersWithOverdueReport(
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        works=SqlWorkRepository(session),
        users=SqlUserRepository(session),
    ).execute()
    return [
        OverdueUserOut(user_id=user.id, name=user.name, email=user.email,
                       overdue_count=count)
        for user, count in ranked
    ]
