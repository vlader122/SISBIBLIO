"""Errores de dominio (capa domain)."""


class DomainError(Exception):
    """Base de todos los errores de negocio."""


class ValidationError(DomainError):
    """Datos de entrada inválidos."""


class DuplicateEmailError(DomainError):
    """Ya existe un usuario con ese correo."""


class DuplicateInventoryCodeError(DomainError):
    """Ya existe un ejemplar con ese código de inventario."""


class InvalidCredentialsError(DomainError):
    """Correo o contraseña incorrectos (mensaje genérico)."""


class InactiveAccountError(DomainError):
    """La cuenta existe pero está desactivada."""


class PermissionDeniedError(DomainError):
    """El rol no permite la operación."""


class NotFoundError(DomainError):
    """El recurso solicitado no existe."""


class CopyNotAvailableError(DomainError):
    """El ejemplar no está disponible para préstamo."""


class LoanLimitReachedError(DomainError):
    """El usuario alcanzó su límite de préstamos activos."""


class OverdueLoansError(DomainError):
    """El usuario tiene préstamos vencidos pendientes."""


class RenewalLimitReachedError(DomainError):
    """El préstamo alcanzó el máximo de renovaciones."""


class PendingReservationsError(DomainError):
    """La obra tiene reservas pendientes en cola."""


class WorkHasAvailableCopiesError(DomainError):
    """La obra tiene copias disponibles: no corresponde reservar."""


class DuplicateReservationError(DomainError):
    """El usuario ya tiene una reserva activa para esa obra."""


class ReservationNotReadyError(DomainError):
    """La reserva no está lista para recoger."""
