"""Endpoints del catálogo (capa interfaces)."""
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.application.catalog_use_cases import (
    GetWorkDetail,
    ListCopiesByStatus,
    RegisterCopy,
    RegisterWork,
    SearchWorks,
    SetCopyStatus,
    EditWork,
)
from src.domain.entities import CopyStatus, User
from src.infrastructure.catalog_repositories import SqlCopyRepository, SqlWorkRepository
from src.infrastructure.database import get_session
from src.interfaces.auth import require_bibliotecario
from src.interfaces.schemas_catalog import (
    CopyCreate,
    CopyOut,
    CopyStatusUpdate,
    CopyWithWorkOut,
    SearchResultsOut,
    WorkCreate,
    WorkDetailOut,
    WorkOut,
    WorkUpdate,
    copy_out,
    work_out,
)

router = APIRouter(prefix="/api", tags=["catalog"])


@router.post("/works", response_model=WorkOut, status_code=status.HTTP_201_CREATED)
def create_work(
    body: WorkCreate,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> WorkOut:
    work = RegisterWork(SqlWorkRepository(session)).execute(**body.model_dump())
    return work_out(work)


@router.get("/works", response_model=SearchResultsOut)
def search_works(
    q: str | None = Query(default=None),
    title: str | None = Query(default=None),
    author: str | None = Query(default=None),
    subject: str | None = Query(default=None),
    isbn: str | None = Query(default=None),
    session: Session = Depends(get_session),
) -> SearchResultsOut:
    """Búsqueda pública del catálogo (OPAC): no requiere token."""
    results = SearchWorks(SqlWorkRepository(session), SqlCopyRepository(session)).execute(
        query=q, title=title, author=author, subject=subject, isbn=isbn
    )
    term = next(
        (t.strip() for t in (q, title, author, subject, isbn) if t and t.strip()),
        None,
    )
    if results:
        message = None
    elif term:
        message = f'Sin resultados para "{term}"'
    else:
        message = "Sin resultados en el catálogo"
    return SearchResultsOut(
        query=term,
        message=message,
        results=[work_out(work, available=avail) for work, avail in results],
    )


@router.get("/works/{work_id}", response_model=WorkDetailOut)
def work_detail(
    work_id: int,
    session: Session = Depends(get_session),
) -> WorkDetailOut:
    work, copies = GetWorkDetail(
        SqlWorkRepository(session), SqlCopyRepository(session)
    ).execute(work_id)
    detail = WorkDetailOut(**work_out(work, available=any(
        str(c.status) == "available" for c in copies
    )).model_dump(), copies=[copy_out(c) for c in copies])
    return detail


@router.patch("/works/{work_id}", response_model=WorkOut)
def edit_work(
    work_id: int,
    body: WorkUpdate,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> WorkOut:
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    work = EditWork(SqlWorkRepository(session)).execute(work_id, **fields)
    return work_out(work)


@router.post("/works/{work_id}/copies", response_model=CopyOut,
             status_code=status.HTTP_201_CREATED)
def create_copy(
    work_id: int,
    body: CopyCreate,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> CopyOut:
    copy = RegisterCopy(SqlWorkRepository(session), SqlCopyRepository(session)).execute(
        work_id=work_id, inventory_code=body.inventory_code
    )
    return copy_out(copy)


@router.post("/copies/{copy_id}/status", response_model=CopyOut)
def set_copy_status(
    copy_id: int,
    body: CopyStatusUpdate,
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> CopyOut:
    copy = SetCopyStatus(SqlCopyRepository(session)).execute(
        copy_id=copy_id, status=body.status
    )
    return copy_out(copy)


@router.get("/copies", response_model=list[CopyWithWorkOut])
def list_copies(
    status: CopyStatus = Query(default=CopyStatus.AVAILABLE),
    _: User = Depends(require_bibliotecario),
    session: Session = Depends(get_session),
) -> list[CopyWithWorkOut]:
    """Ejemplares por estado con su obra: selector de la pantalla de
    circulación (evita escribir IDs a mano)."""
    pairs = ListCopiesByStatus(SqlWorkRepository(session), SqlCopyRepository(session)
                               ).execute(status)
    return [
        CopyWithWorkOut(
            id=copy.id,
            work_id=work.id,
            inventory_code=copy.inventory_code,
            status=copy.status,
            work_title=work.title,
        )
        for copy, work in pairs
    ]
