"""Entidades de negocio (capa domain) — sin dependencias externas."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from src.domain.errors import CopyNotAvailableError


class UserType(StrEnum):
    ALUMNO = "alumno"
    DOCENTE = "docente"
    STAFF = "staff"


class Role(StrEnum):
    BIBLIOTECARIO = "bibliotecario"
    USUARIO = "usuario"


class CopyStatus(StrEnum):
    AVAILABLE = "available"
    LOANED = "loaned"
    RESERVED = "reserved"          # apartado para recogida
    OUT_OF_SERVICE = "out_of_service"


class ReservationStatus(StrEnum):
    PENDING = "pending"            # en cola
    READY = "ready"                # lista para recoger
    COMPLETED = "completed"        # recogida = completada
    EXPIRED = "expired"            # no recogida a tiempo
    CANCELED = "canceled"          # cancelada por el usuario


@dataclass
class User:
    name: str
    email: str
    id_number: str
    user_type: UserType
    role: Role
    password_hash: str
    active: bool = True
    id: int | None = None


@dataclass
class Work:
    title: str
    author: str
    publisher: str = ""
    year: int | None = None
    isbn: str = ""
    subjects: list[str] = field(default_factory=list)
    id: int | None = None


@dataclass
class Copy:
    work_id: int
    inventory_code: str
    status: CopyStatus = CopyStatus.AVAILABLE
    id: int | None = None

    def lend(self, *, allow_reserved: bool = False) -> None:
        """Transición: disponible -> prestado (o apartado -> prestado en recogida)."""
        if self.status == CopyStatus.RESERVED and allow_reserved:
            self.status = CopyStatus.LOANED
            return
        if self.status != CopyStatus.AVAILABLE:
            if self.status == CopyStatus.RESERVED:
                raise CopyNotAvailableError(
                    "El ejemplar está apartado para una reserva pendiente de recogida"
                )
            raise CopyNotAvailableError("El ejemplar no está disponible")
        self.status = CopyStatus.LOANED

    def release(self, *, has_pending_reservation: bool = False) -> None:
        """Transición al devolver: prestado -> apartado (si hay cola) o disponible."""
        self.status = (
            CopyStatus.RESERVED if has_pending_reservation else CopyStatus.AVAILABLE
        )

    def hold(self) -> None:
        """Transición: prestado -> apartado para recogida."""
        if self.status != CopyStatus.LOANED:
            raise CopyNotAvailableError("Solo se puede apartar un ejemplar prestado")
        self.status = CopyStatus.RESERVED

    def take_out_of_service(self) -> None:
        if self.status in (CopyStatus.LOANED, CopyStatus.RESERVED):
            raise CopyNotAvailableError(
                "No se puede sacar de servicio un ejemplar prestado o apartado"
            )
        self.status = CopyStatus.OUT_OF_SERVICE

    def restore_to_service(self) -> None:
        if self.status != CopyStatus.OUT_OF_SERVICE:
            raise CopyNotAvailableError("El ejemplar no está fuera de servicio")
        self.status = CopyStatus.AVAILABLE


@dataclass
class Loan:
    copy_id: int
    user_id: int
    loaned_at: datetime
    due_at: datetime
    returned_at: datetime | None = None
    renewals_count: int = 0
    id: int | None = None

    @property
    def is_active(self) -> bool:
        return self.returned_at is None


@dataclass
class Reservation:
    work_id: int
    user_id: int
    status: ReservationStatus = ReservationStatus.PENDING
    created_at: datetime | None = None
    copy_id: int | None = None
    ready_until: datetime | None = None
    id: int | None = None
