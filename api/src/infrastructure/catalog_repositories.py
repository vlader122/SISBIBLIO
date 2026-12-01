"""Repositorios de obras y ejemplares (infraestructura -> dominio)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.entities import Copy, CopyStatus, Work
from src.domain.errors import DuplicateInventoryCodeError, NotFoundError
from src.infrastructure.models import CopyModel, WorkModel


class SqlWorkRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _to_domain(row: WorkModel) -> Work:
        return Work(
            id=row.id,
            title=row.title,
            author=row.author,
            publisher=row.publisher,
            year=row.year,
            isbn=row.isbn,
            subjects=[s for s in row.subjects.split(",") if s],
        )

    @staticmethod
    def _to_model(work: Work) -> WorkModel:
        return WorkModel(
            id=work.id,
            title=work.title,
            author=work.author,
            publisher=work.publisher,
            year=work.year,
            isbn=work.isbn,
            subjects=",".join(work.subjects),
        )

    def add(self, work: Work) -> Work:
        row = self._to_model(work)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return self._to_domain(row)

    def get_by_id(self, work_id: int) -> Work | None:
        row = self._session.get(WorkModel, work_id)
        return self._to_domain(row) if row else None

    def save(self, work: Work) -> Work:
        row = self._session.get(WorkModel, work.id)
        if row is None:
            return self.add(work)
        row.title = work.title
        row.author = work.author
        row.publisher = work.publisher
        row.year = work.year
        row.isbn = work.isbn
        row.subjects = ",".join(work.subjects)
        self._session.commit()
        return self._to_domain(row)

    def find(self, *, query: str | None = None, title: str | None = None,
             author: str | None = None, subject: str | None = None,
             isbn: str | None = None) -> list[Work]:
        stmt = select(WorkModel)
        if query:
            like = f"%{query}%"
            stmt = stmt.where(
                (WorkModel.title.ilike(like))
                | (WorkModel.author.ilike(like))
                | (WorkModel.subjects.ilike(like))
                | (WorkModel.isbn.ilike(like))
            )
        if title:
            stmt = stmt.where(WorkModel.title.ilike(f"%{title}%"))
        if author:
            stmt = stmt.where(WorkModel.author.ilike(f"%{author}%"))
        if subject:
            stmt = stmt.where(WorkModel.subjects.ilike(f"%{subject}%"))
        if isbn:
            stmt = stmt.where(WorkModel.isbn.ilike(f"%{isbn}%"))
        rows = self._session.execute(stmt.order_by(WorkModel.title)).scalars().all()
        return [self._to_domain(r) for r in rows]


class SqlCopyRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _to_domain(row: CopyModel) -> Copy:
        return Copy(
            id=row.id,
            work_id=row.work_id,
            inventory_code=row.inventory_code,
            status=CopyStatus(row.status),
        )

    @staticmethod
    def _to_model(copy: Copy) -> CopyModel:
        return CopyModel(
            id=copy.id,
            work_id=copy.work_id,
            inventory_code=copy.inventory_code,
            status=str(copy.status),
        )

    def add(self, copy: Copy) -> Copy:
        if self.get_by_inventory_code(copy.inventory_code) is not None:
            raise DuplicateInventoryCodeError(
                f"El código de inventario '{copy.inventory_code}' ya está en uso"
            )
        row = self._to_model(copy)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return self._to_domain(row)

    def get_by_id(self, copy_id: int) -> Copy | None:
        row = self._session.get(CopyModel, copy_id)
        return self._to_domain(row) if row else None

    def get_by_inventory_code(self, code: str) -> Copy | None:
        row = self._session.execute(
            select(CopyModel).where(CopyModel.inventory_code == code)
        ).scalar_one_or_none()
        return self._to_domain(row) if row else None

    def save(self, copy: Copy) -> Copy:
        row = self._session.get(CopyModel, copy.id)
        if row is None:
            return self.add(copy)
        row.status = str(copy.status)
        self._session.commit()
        return self._to_domain(row)

    def list_by_work(self, work_id: int) -> list[Copy]:
        rows = self._session.execute(
            select(CopyModel).where(CopyModel.work_id == work_id)
            .order_by(CopyModel.inventory_code)
        ).scalars().all()
        return [self._to_domain(r) for r in rows]

    def list_by_status(self, status: CopyStatus) -> list[Copy]:
        rows = self._session.execute(
            select(CopyModel).where(CopyModel.status == str(status))
            .order_by(CopyModel.inventory_code)
        ).scalars().all()
        return [self._to_domain(r) for r in rows]

    def any_available(self, work_id: int) -> bool:
        return any(
            c.status == CopyStatus.AVAILABLE for c in self.list_by_work(work_id)
        )

    def lock_by_id(self, copy_id: int) -> Copy:
        """Carga el ejemplar para actualización (bloqueo en SQLite implícito)."""
        row = self._session.get(CopyModel, copy_id, with_for_update=True)
        if row is None:
            raise NotFoundError("Ejemplar no encontrado")
        return self._to_domain(row)
