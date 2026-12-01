"""Schemas del catálogo (capa interfaces)."""
from pydantic import BaseModel, Field

from src.domain.entities import Copy, CopyStatus, Work


class WorkCreate(BaseModel):
    # La validación de obligatoriedad vive en el dominio (mensaje en español)
    title: str = ""
    author: str = ""
    publisher: str = ""
    year: int | None = None
    isbn: str = ""
    subjects: list[str] = Field(default_factory=list)


class WorkUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    author: str | None = Field(default=None, min_length=1)
    publisher: str | None = None
    year: int | None = None
    isbn: str | None = None
    subjects: list[str] | None = None


class CopyOut(BaseModel):
    id: int
    work_id: int
    inventory_code: str
    status: CopyStatus


class WorkOut(BaseModel):
    id: int
    title: str
    author: str
    publisher: str
    year: int | None
    isbn: str
    subjects: list[str]
    available: bool | None = None


class WorkDetailOut(WorkOut):
    copies: list[CopyOut] = Field(default_factory=list)


class SearchResultsOut(BaseModel):
    """Respuesta de la búsqueda pública (OPAC): incluye el término buscado
    y un mensaje cuando no hay coincidencias (spec opac: 'Sin resultados')."""
    query: str | None = None
    message: str | None = None
    results: list[WorkOut] = Field(default_factory=list)


class CopyCreate(BaseModel):
    inventory_code: str = Field(min_length=1)


class CopyStatusUpdate(BaseModel):
    status: str  # "available" | "out_of_service"


class CopyWithWorkOut(BaseModel):
    """Ejemplar con el título de su obra (selector de circulación)."""
    id: int
    work_id: int
    inventory_code: str
    status: CopyStatus
    work_title: str


def work_out(work: Work, available: bool | None = None) -> WorkOut:
    return WorkOut(
        id=work.id,
        title=work.title,
        author=work.author,
        publisher=work.publisher,
        year=work.year,
        isbn=work.isbn,
        subjects=work.subjects,
        available=available,
    )


def copy_out(copy: Copy) -> CopyOut:
    return CopyOut(
        id=copy.id,
        work_id=copy.work_id,
        inventory_code=copy.inventory_code,
        status=copy.status,
    )
