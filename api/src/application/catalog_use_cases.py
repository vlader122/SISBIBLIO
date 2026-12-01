"""Casos de uso de catalog (capa application)."""
from src.application.ports import CopyRepository, WorkRepository
from src.domain.entities import Copy, CopyStatus, Work
from src.domain.errors import NotFoundError, ValidationError


class RegisterWork:
    def __init__(self, works: WorkRepository) -> None:
        self._works = works

    def execute(self, *, title: str, author: str, publisher: str = "",
                year: int | None = None, isbn: str = "",
                subjects: list[str] | None = None) -> Work:
        if not title.strip():
            raise ValidationError("El título es obligatorio")
        if not author.strip():
            raise ValidationError("El autor es obligatorio")
        return self._works.add(
            Work(
                title=title.strip(),
                author=author.strip(),
                publisher=publisher.strip(),
                year=year,
                isbn=isbn.strip(),
                subjects=[s.strip() for s in (subjects or []) if s.strip()],
            )
        )


class RegisterCopy:
    def __init__(self, works: WorkRepository, copies: CopyRepository) -> None:
        self._works = works
        self._copies = copies

    def execute(self, *, work_id: int, inventory_code: str) -> Copy:
        if not inventory_code.strip():
            raise ValidationError("El código de inventario es obligatorio")
        if self._works.get_by_id(work_id) is None:
            raise NotFoundError("Obra no encontrada")
        return self._copies.add(
            Copy(work_id=work_id, inventory_code=inventory_code.strip())
        )


class SearchWorks:
    def __init__(self, works: WorkRepository, copies: CopyRepository) -> None:
        self._works = works
        self._copies = copies

    def execute(self, *, query: str | None = None, title: str | None = None,
                author: str | None = None, subject: str | None = None,
                isbn: str | None = None) -> list[tuple[Work, bool]]:
        """Devuelve (obra, tiene_disponible) para cada resultado."""
        works = self._works.find(
            query=query, title=title, author=author, subject=subject, isbn=isbn
        )
        return [(w, self._copies.any_available(w.id)) for w in works]


class EditWork:
    def __init__(self, works: WorkRepository) -> None:
        self._works = works

    def execute(self, work_id: int, **fields) -> Work:
        work = self._works.get_by_id(work_id)
        if work is None:
            raise NotFoundError("Obra no encontrada")
        if "title" in fields:
            if not fields["title"].strip():
                raise ValidationError("El título es obligatorio")
            work.title = fields["title"].strip()
        if "author" in fields:
            if not fields["author"].strip():
                raise ValidationError("El autor es obligatorio")
            work.author = fields["author"].strip()
        if "publisher" in fields:
            work.publisher = fields["publisher"].strip()
        if "year" in fields:
            work.year = fields["year"]
        if "isbn" in fields:
            work.isbn = fields["isbn"].strip()
        if "subjects" in fields:
            work.subjects = [s.strip() for s in fields["subjects"] if s.strip()]
        return self._works.save(work)


class SetCopyStatus:
    def __init__(self, copies: CopyRepository) -> None:
        self._copies = copies

    def execute(self, *, copy_id: int, status: str) -> Copy:
        copy = self._copies.get_by_id(copy_id)
        if copy is None:
            raise NotFoundError("Ejemplar no encontrado")
        if status == "out_of_service":
            copy.take_out_of_service()
        elif status == "available":
            copy.restore_to_service()
        else:
            raise ValidationError(
                "Estado no editable directamente: use préstamo, devolución o recogida"
            )
        return self._copies.save(copy)


class GetWorkDetail:
    def __init__(self, works: WorkRepository, copies: CopyRepository) -> None:
        self._works = works
        self._copies = copies

    def execute(self, work_id: int) -> tuple[Work, list[Copy]]:
        work = self._works.get_by_id(work_id)
        if work is None:
            raise NotFoundError("Obra no encontrada")
        return work, self._copies.list_by_work(work_id)


class ListCopiesByStatus:
    """Listado de ejemplares por estado con su obra, para que el
    bibliotecario elija sin escribir IDs (pantalla de circulación)."""

    def __init__(self, works: WorkRepository, copies: CopyRepository) -> None:
        self._works = works
        self._copies = copies

    def execute(self, status: CopyStatus) -> list[tuple[Copy, Work]]:
        result = []
        for copy in self._copies.list_by_status(status):
            work = self._works.get_by_id(copy.work_id)
            if work is not None:
                result.append((copy, work))
        return result
