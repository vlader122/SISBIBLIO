"""Endpoints de circulación (capa interfaces)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.application.circulation_use_cases import LendCopy, RenewLoan, ReturnCopy
from src.domain.entities import Role, User
from src.infrastructure.catalog_repositories import SqlCopyRepository
from src.infrastructure.database import get_session
from src.infrastructure.loan_repository import SqlLoanLimitsRepository, SqlLoanRepository
from src.infrastructure.reservation_repository import SqlReservationRepository
from src.infrastructure.settings_repository import SqlSettingsRepository
from src.infrastructure.user_repository import SqlUserRepository
from src.interfaces.auth import get_current_user, require_bibliotecario
from src.interfaces.schemas_loans import LoanCreate, LoanOut

router = APIRouter(prefix="/api", tags=["circulation"])


def _loan_out(loan) -> LoanOut:
    return LoanOut(
        id=loan.id,
        copy_id=loan.copy_id,
        user_id=loan.user_id,
        loaned_at=loan.loaned_at,
        due_at=loan.due_at,
        returned_at=loan.returned_at,
        renewals_count=loan.renewals_count,
    )


@router.post("/loans", response_model=LoanOut, status_code=status.HTTP_201_CREATED)
def lend(
    body: LoanCreate,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> LoanOut:
    loan = LendCopy(
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        users=SqlUserRepository(session),
        limits=SqlLoanLimitsRepository(session),
    ).execute(copy_id=body.copy_id, user_id=body.user_id)
    return _loan_out(loan)


@router.post("/loans/{loan_id}/return", response_model=LoanOut)
def return_loan(
    loan_id: int,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> LoanOut:
    loan = ReturnCopy(
        loans=SqlLoanRepository(session),
        copies=SqlCopyRepository(session),
        reservations=SqlReservationRepository(session),
        settings=SqlSettingsRepository(session),
    ).execute(loan_id=loan_id)
    return _loan_out(loan)


@router.post("/loans/{loan_id}/renew", response_model=LoanOut)
def renew(
    loan_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> LoanOut:
    loans = SqlLoanRepository(session)
    existing = loans.get_by_id(loan_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    if user.role != Role.BIBLIOTECARIO and existing.user_id != user.id:
        raise HTTPException(status_code=403, detail="No tienes permisos para esta operación")
    loan = RenewLoan(
        loans=loans,
        copies=SqlCopyRepository(session),
        reservations=SqlReservationRepository(session),
        limits=SqlLoanLimitsRepository(session),
        users=SqlUserRepository(session),
    ).execute(loan_id=loan_id)
    return _loan_out(loan)
