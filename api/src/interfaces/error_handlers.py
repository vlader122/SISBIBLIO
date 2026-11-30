"""Mapeo de errores de dominio a respuestas HTTP (capa interfaces)."""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.domain import errors

# Starlette resuelve por MRO: registrar DomainError cubre todas las subclases
_STATUS = {
    errors.DomainError: status.HTTP_400_BAD_REQUEST,
    errors.ValidationError: status.HTTP_400_BAD_REQUEST,
    errors.DuplicateEmailError: status.HTTP_409_CONFLICT,
    errors.DuplicateInventoryCodeError: status.HTTP_409_CONFLICT,
    errors.InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    errors.InactiveAccountError: status.HTTP_403_FORBIDDEN,
    errors.PermissionDeniedError: status.HTTP_403_FORBIDDEN,
    errors.NotFoundError: status.HTTP_404_NOT_FOUND,
    errors.CopyNotAvailableError: status.HTTP_409_CONFLICT,
    errors.LoanLimitReachedError: status.HTTP_409_CONFLICT,
    errors.OverdueLoansError: status.HTTP_409_CONFLICT,
    errors.RenewalLimitReachedError: status.HTTP_409_CONFLICT,
    errors.PendingReservationsError: status.HTTP_409_CONFLICT,
    errors.WorkHasAvailableCopiesError: status.HTTP_409_CONFLICT,
    errors.DuplicateReservationError: status.HTTP_409_CONFLICT,
    errors.ReservationNotReadyError: status.HTTP_409_CONFLICT,
}


def _domain_error_handler(request: Request, exc: errors.DomainError) -> JSONResponse:
    code = _STATUS.get(type(exc), status.HTTP_400_BAD_REQUEST)
    return JSONResponse(status_code=code, content={"detail": str(exc)})


def register_error_handlers(app: FastAPI) -> None:
    for exc, code in _STATUS.items():
        app.add_exception_handler(exc, _domain_error_handler)
