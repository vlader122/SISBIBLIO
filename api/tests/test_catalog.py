"""Spec catalog: obras, ejemplares y estados."""
import pytest

from src.domain.entities import Copy, CopyStatus
from src.domain.errors import CopyNotAvailableError
from tests.conftest import auth, login_token, make_user


@pytest.fixture()
def librarian_token(client, session):
    make_user(session)
    return login_token(client, "biblio@uni.edu", "secret123")


def create_work(client, token, **overrides):
    payload = {"title": "Cálculo", "author": "Larson", **overrides}
    response = client.post("/api/works", json=payload, headers=auth(token))
    assert response.status_code == 201, response.text
    return response.json()


# --- 3.1 La obra se guarda con sus campos --------------------------

def test_work_saves_all_fields(client, librarian_token):
    work = create_work(
        client, librarian_token,
        publisher="McGraw-Hill", year=2018, isbn="978-1-305-27184-1",
        subjects=["Matemáticas", "Cálculo"],
    )

    detail = client.get(f"/api/works/{work['id']}").json()
    assert detail["title"] == "Cálculo"
    assert detail["author"] == "Larson"
    assert detail["publisher"] == "McGraw-Hill"
    assert detail["year"] == 2018
    assert detail["isbn"] == "978-1-305-27184-1"
    assert detail["subjects"] == ["Matemáticas", "Cálculo"]


# --- 3.2 Título obligatorio ----------------------------------------

def test_work_without_title_is_rejected(client, librarian_token):
    response = client.post(
        "/api/works", json={"title": "", "author": "Larson"},
        headers=auth(librarian_token),
    )
    assert response.status_code == 400
    assert "título" in response.json()["detail"].lower()


# --- 3.3 Código de inventario único ---------------------------------

def test_duplicate_inventory_code_is_rejected(client, librarian_token):
    work = create_work(client, librarian_token)
    first = client.post(
        f"/api/works/{work['id']}/copies",
        json={"inventory_code": "LIB-001"},
        headers=auth(librarian_token),
    )
    assert first.status_code == 201

    second = client.post(
        f"/api/works/{work['id']}/copies",
        json={"inventory_code": "LIB-001"},
        headers=auth(librarian_token),
    )
    assert second.status_code == 409
    assert "LIB-001" in second.json()["detail"]


# --- 3.4 Editar y consultar ----------------------------------------

def test_edit_reflects_immediately_in_query(client, librarian_token):
    work = create_work(client, librarian_token)

    edited = client.patch(
        f"/api/works/{work['id']}",
        json={"publisher": "Pearson"},
        headers=auth(librarian_token),
    )
    assert edited.status_code == 200
    assert edited.json()["publisher"] == "Pearson"

    detail = client.get(f"/api/works/{work['id']}").json()
    assert detail["publisher"] == "Pearson"


# --- 3.5 Estados del ejemplar --------------------------------------

def test_copy_status_transitions_and_out_of_service(client, librarian_token):
    work = create_work(client, librarian_token)
    copy = client.post(
        f"/api/works/{work['id']}/copies",
        json={"inventory_code": "LIB-002"},
        headers=auth(librarian_token),
    ).json()
    assert copy["status"] == "available"

    taken = client.post(
        f"/api/copies/{copy['id']}/status",
        json={"status": "out_of_service"},
        headers=auth(librarian_token),
    )
    assert taken.status_code == 200
    assert taken.json()["status"] == "out_of_service"

    restored = client.post(
        f"/api/copies/{copy['id']}/status",
        json={"status": "available"},
        headers=auth(librarian_token),
    )
    assert restored.json()["status"] == "available"


def test_lending_twice_is_blocked_at_domain_level():
    copy = Copy(work_id=1, inventory_code="X-1")
    copy.lend()
    assert copy.status == CopyStatus.LOANED

    with pytest.raises(CopyNotAvailableError):
        copy.lend()  # un ejemplar prestado no se puede prestar de nuevo

    with pytest.raises(CopyNotAvailableError):
        copy.take_out_of_service()  # prestado no sale de servicio


# --- 3.1 Registrar dos ejemplares: ambos disponibles -----------------

def test_two_copies_of_same_work_are_listed_available(client, librarian_token):
    work = create_work(client, librarian_token)
    for code in ("LIB-DOS-1", "LIB-DOS-2"):
        response = client.post(
            f"/api/works/{work['id']}/copies",
            json={"inventory_code": code},
            headers=auth(librarian_token),
        )
        assert response.status_code == 201

    detail = client.get(f"/api/works/{work['id']}").json()
    assert len(detail["copies"]) == 2
    assert all(c["status"] == "available" for c in detail["copies"])
    assert detail["available"] is True


# --- 3.5 Fuera de servicio y apartado no se pueden prestar -----------

def test_out_of_service_copy_cannot_be_lent():
    copy = Copy(work_id=1, inventory_code="X-2")
    copy.take_out_of_service()

    with pytest.raises(CopyNotAvailableError):
        copy.lend()


def test_reserved_copy_cannot_be_lent_to_others():
    copy = Copy(work_id=1, inventory_code="X-3")
    copy.lend()
    copy.hold()  # apartado para una reserva

    with pytest.raises(CopyNotAvailableError):
        copy.lend()


# --- Listado de ejemplares para el selector de circulación -----------

def test_list_available_copies_includes_work_title(client, librarian_token):
    work = create_work(client, librarian_token)
    for code in ("LIB-SEL-1", "LIB-SEL-2"):
        client.post(
            f"/api/works/{work['id']}/copies",
            json={"inventory_code": code},
            headers=auth(librarian_token),
        )

    response = client.get("/api/copies?status=available", headers=auth(librarian_token))

    assert response.status_code == 200
    rows = [c for c in response.json() if c["inventory_code"].startswith("LIB-SEL")]
    assert len(rows) == 2
    assert all(r["work_title"] == "Cálculo" for r in rows)
    assert all(r["status"] == "available" for r in rows)


def test_list_available_copies_excludes_loanied_ones(client, librarian_token):
    work = create_work(client, librarian_token)
    copy = client.post(
        f"/api/works/{work['id']}/copies",
        json={"inventory_code": "LIB-PREST"},
        headers=auth(librarian_token),
    ).json()
    me = client.get("/api/users/me", headers=auth(librarian_token)).json()
    lend = client.post(
        "/api/loans", json={"copy_id": copy["id"], "user_id": me["id"]},
        headers=auth(librarian_token),
    )
    assert lend.status_code == 201, lend.text

    response = client.get("/api/copies?status=available", headers=auth(librarian_token))

    assert response.status_code == 200
    codes = [c["inventory_code"] for c in response.json()]
    assert "LIB-PREST" not in codes  # prestado: no entra en el selector


def test_list_copies_rejected_for_role_usuario(client, session):
    from src.domain.entities import Role, UserType

    make_user(session, email="alumna@uni.edu", role=Role.USUARIO,
              user_type=UserType.ALUMNO)
    token = login_token(client, "alumna@uni.edu", "secret123")

    response = client.get("/api/copies?status=available", headers=auth(token))

    assert response.status_code == 403


def test_list_copies_rejects_unknown_status(client, librarian_token):
    response = client.get(
        "/api/copies?status=volando", headers=auth(librarian_token)
    )

    assert response.status_code == 422  # FastAPI valida el enum
