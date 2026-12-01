"""Spec opac: búsqueda pública, detalle de obra y mensaje de sin resultados."""
from src.infrastructure.catalog_repositories import SqlCopyRepository
from tests.conftest import auth, login_token, make_user


def create_catalog(client, session, *, title="Cálculo", author="Larson",
                    subjects=("Matemáticas",), isbn="978-1-305-27184-1",
                    copies=1):
    """Bibliotecario crea una obra con N copias y devuelve (token, obra, copias)."""
    make_user(session)
    token = login_token(client, "biblio@uni.edu", "secret123")
    work = client.post(
        "/api/works",
        json={"title": title, "author": author, "subjects": list(subjects),
              "isbn": isbn},
        headers=auth(token),
    ).json()
    copy_ids = [
        client.post(
            f"/api/works/{work['id']}/copies",
            json={"inventory_code": f"OP-{i}"},
            headers=auth(token),
        ).json()["id"]
        for i in range(copies)
    ]
    return token, work, copy_ids


# --- 6.1 Búsqueda pública sin token ----------------------------------

def test_search_responds_without_authentication(client, session):
    create_catalog(client, session)

    # Sin cabecera Authorization: el OPAC no pide credenciales
    response = client.get("/api/works", params={"q": "Cálculo"})

    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 1
    assert results[0]["title"] == "Cálculo"


def test_search_by_each_field_without_token(client, session):
    create_catalog(client, session)

    by_title = client.get("/api/works", params={"title": "Cál"}).json()["results"]
    by_author = client.get("/api/works", params={"author": "Larson"}).json()["results"]
    by_subject = client.get("/api/works", params={"subject": "Matemáticas"}).json()["results"]
    by_isbn = client.get("/api/works", params={"isbn": "978-1-305"}).json()["results"]

    assert [w["title"] for w in by_title] == ["Cálculo"]
    assert [w["title"] for w in by_author] == ["Cálculo"]
    assert [w["title"] for w in by_subject] == ["Cálculo"]
    assert [w["title"] for w in by_isbn] == ["Cálculo"]


# --- 6.1 Resultados con disponibilidad -------------------------------

def test_result_reports_availability(client, session):
    _, work, copy_ids = create_catalog(client, session, copies=1)
    me = client.get("/api/users/me", headers=auth(
        login_token(client, "biblio@uni.edu", "secret123"))).json()["id"]
    client.post("/api/loans", json={"copy_id": copy_ids[0], "user_id": me},
                headers=auth(login_token(client, "biblio@uni.edu", "secret123")))

    results = client.get("/api/works", params={"q": "Cálculo"}).json()["results"]

    assert results[0]["available"] is False  # sin copias disponibles


# --- 6.2 Detalle de obra con estado de cada ejemplar -----------------

def test_detail_shows_every_copy_status_including_reserved(client, session):
    _, work, copy_ids = create_catalog(client, session, copies=2)
    copies = SqlCopyRepository(session)
    loaned = copies.get_by_id(copy_ids[0])
    loaned.lend()
    loaned.hold()  # apartado para una reserva
    copies.save(loaned)

    detail = client.get(f"/api/works/{work['id']}")

    assert detail.status_code == 200
    statuses = {c["inventory_code"]: c["status"] for c in detail.json()["copies"]}
    assert statuses["OP-0"] == "reserved"   # apartado
    assert statuses["OP-1"] == "available"
    assert detail.json()["available"] is True  # OP-1 sigue disponible


# --- 6.2 Sin resultados ----------------------------------------------

def test_search_without_matches_returns_message_with_term(client, session):
    create_catalog(client, session)

    response = client.get("/api/works", params={"q": "Zzzz"})

    assert response.status_code == 200
    body = response.json()
    assert body["results"] == []
    assert body["message"] == 'Sin resultados para "Zzzz"'
    # sin datos internos del sistema
    assert "Traceback" not in body["message"]
    assert "db" not in body["message"].lower()
