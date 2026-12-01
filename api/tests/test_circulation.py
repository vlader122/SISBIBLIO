"""Spec circulation: préstamo, devolución, renovación y límites."""
from datetime import datetime, timedelta

from src.domain.entities import Role, UserType
from src.infrastructure.models import LoanLimitModel, LoanModel, ReservationModel
from tests.conftest import auth, login_token, make_user


def setup_loan(client, session, *, email="alumna@uni.edu"):
    """Crea bibliotecario, usuario, obra y ejemplar; devuelve ids."""
    make_user(session)
    make_user(session, email=email, role=Role.USUARIO, user_type=UserType.ALUMNO)
    biblio = login_token(client, "biblio@uni.edu", "secret123")
    work = client.post(
        "/api/works", json={"title": "Álgebra", "author": "Doe"},
        headers=auth(biblio),
    ).json()
    copy = client.post(
        f"/api/works/{work['id']}/copies",
        json={"inventory_code": f"LIB-{email.split('@')[0].upper()}"},
        headers=auth(biblio),
    ).json()
    user_id = client.get(
        "/api/users/me", headers=auth(login_token(client, email, "secret123"))
    ).json()["id"]
    return biblio, work, copy, user_id


# --- 4.1 Límites leídos de la tabla configurable --------------------

def test_loan_limits_are_read_from_table(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    # Límite personalizado: 1 préstamo en lugar del default (alumno = 3)
    session.add(LoanLimitModel(user_type="alumno", max_loans=1, max_renewals=1, loan_days=14))
    session.commit()

    first = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                        headers=auth(biblio))
    assert first.status_code == 201

    other = client.post(
        f"/api/works/{work['id']}/copies",
        json={"inventory_code": "LIB-SEGUNDO"},
        headers=auth(biblio),
    ).json()
    second = client.post("/api/loans", json={"copy_id": other["id"], "user_id": user_id},
                         headers=auth(biblio))
    assert second.status_code == 409  # la tabla dice 1, no el default 3
    assert "límite" in second.json()["detail"].lower()


# --- 4.2 Préstamo exitoso --------------------------------------------

def test_successful_loan_creates_record_and_marks_copy(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)

    response = client.post(
        "/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
        headers=auth(biblio),
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["copy_id"] == copy["id"]
    assert body["user_id"] == user_id
    assert body["returned_at"] is None
    # vencimiento = hoy + 14 días (límite por defecto de alumno)
    expected = datetime.now() + timedelta(days=14)
    assert abs((datetime.fromisoformat(body["due_at"]) - expected).total_seconds()) < 120

    detail = client.get(f"/api/works/{work['id']}").json()
    assert next(c for c in detail["copies"] if c["id"] == copy["id"])["status"] == "loaned"


# --- 4.3 Rechazos ------------------------------------------------------

def test_teacher_loan_registered_normally(client, session):
    """Spec: un docente con menos préstamos que su límite toma un ejemplar."""
    make_user(session)
    make_user(session, email="profe@uni.edu", role=Role.USUARIO,
              user_type=UserType.DOCENTE)
    biblio = login_token(client, "biblio@uni.edu", "secret123")
    work = client.post("/api/works", json={"title": "Cálculo", "author": "Doe"},
                       headers=auth(biblio)).json()
    copy = client.post(f"/api/works/{work['id']}/copies",
                       json={"inventory_code": "LIB-DOCENTE"},
                       headers=auth(biblio)).json()
    profe_id = client.get("/api/users/me",
                          headers=auth(login_token(client, "profe@uni.edu", "secret123"))
                          ).json()["id"]

    response = client.post("/api/loans",
                           json={"copy_id": copy["id"], "user_id": profe_id},
                           headers=auth(biblio))

    assert response.status_code == 201, response.text
    assert response.json()["user_id"] == profe_id

def test_loan_of_unavailable_copy_is_rejected(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                headers=auth(biblio))

    again = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                        headers=auth(biblio))
    assert again.status_code == 409
    assert "no está disponible" in again.json()["detail"].lower()


def test_loan_of_out_of_service_copy_is_rejected(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    taken = client.post(
        f"/api/copies/{copy['id']}/status",
        json={"status": "out_of_service"},
        headers=auth(biblio),
    )
    assert taken.status_code == 200

    response = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                           headers=auth(biblio))
    assert response.status_code == 409
    assert "no está disponible" in response.json()["detail"].lower()


def test_loan_rejected_when_user_at_limit(client, session):
    make_user(session)
    make_user(session, email="alumna@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    session.add(LoanLimitModel(user_type="alumno", max_loans=1, max_renewals=1, loan_days=14))
    session.commit()
    biblio = login_token(client, "biblio@uni.edu", "secret123")
    user_id = client.get("/api/users/me",
                         headers=auth(login_token(client, "alumna@uni.edu", "secret123"))).json()["id"]

    # Primer préstamo: dentro del límite de 1
    work1 = client.post("/api/works", json={"title": "Obra A", "author": "X"},
                        headers=auth(biblio)).json()
    copy1 = client.post(f"/api/works/{work1['id']}/copies",
                        json={"inventory_code": "LIB-A"}, headers=auth(biblio)).json()
    first = client.post("/api/loans", json={"copy_id": copy1["id"], "user_id": user_id},
                        headers=auth(biblio))
    assert first.status_code == 201

    # Segundo préstamo: límite alcanzado
    work2 = client.post("/api/works", json={"title": "Obra B", "author": "X"},
                        headers=auth(biblio)).json()
    copy2 = client.post(f"/api/works/{work2['id']}/copies",
                        json={"inventory_code": "LIB-B"}, headers=auth(biblio)).json()
    second = client.post("/api/loans", json={"copy_id": copy2["id"], "user_id": user_id},
                         headers=auth(biblio))
    assert second.status_code == 409
    assert "límite" in second.json()["detail"].lower()


def test_loan_rejected_when_user_has_overdue(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    loan = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                       headers=auth(biblio)).json()
    # Forzar vencido: retroceder el due_at directamente en la BD
    from src.infrastructure.models import LoanModel
    row = session.get(LoanModel, loan["id"])
    row.due_at = datetime.now() - timedelta(days=1)
    session.commit()

    other = client.post(f"/api/works/{work['id']}/copies",
                        json={"inventory_code": "LIB-OTRO"}, headers=auth(biblio)).json()
    response = client.post("/api/loans", json={"copy_id": other["id"], "user_id": user_id},
                           headers=auth(biblio))
    assert response.status_code == 409
    assert "pendiente por devolver" in response.json()["detail"].lower()


# --- 4.4 Devolución ------------------------------------------------------

def test_return_closes_loan_and_frees_copy(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    loan = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                       headers=auth(biblio)).json()

    response = client.post(f"/api/loans/{loan['id']}/return", headers=auth(biblio))

    assert response.status_code == 200
    assert response.json()["returned_at"] is not None
    detail = client.get(f"/api/works/{work['id']}").json()
    assert next(c for c in detail["copies"] if c["id"] == copy["id"])["status"] == "available"

    # Devolver dos veces: el préstamo ya no está activo
    again = client.post(f"/api/loans/{loan['id']}/return", headers=auth(biblio))
    assert again.status_code == 404


# --- 4.5 Renovación ------------------------------------------------------

def test_renew_extends_due_date(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    loan = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                       headers=auth(biblio)).json()

    response = client.post(f"/api/loans/{loan['id']}/renew", headers=auth(biblio))

    assert response.status_code == 200
    body = response.json()
    assert body["renewals_count"] == 1
    assert datetime.fromisoformat(body["due_at"]) > datetime.fromisoformat(loan["due_at"])


def test_renew_rejected_after_max_renewals(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    session.add(LoanLimitModel(user_type="alumno", max_loans=3, max_renewals=1, loan_days=14))
    session.commit()
    loan = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                       headers=auth(biblio)).json()

    first = client.post(f"/api/loans/{loan['id']}/renew", headers=auth(biblio))
    assert first.status_code == 200

    second = client.post(f"/api/loans/{loan['id']}/renew", headers=auth(biblio))
    assert second.status_code == 409
    assert "renovaciones" in second.json()["detail"].lower()


def test_renew_rejected_when_work_has_pending_reservations(client, session):
    biblio, work, copy, user_id = setup_loan(client, session)
    loan = client.post("/api/loans", json={"copy_id": copy["id"], "user_id": user_id},
                       headers=auth(biblio)).json()
    # Otra persona tiene una reserva pendiente para la obra
    make_user(session, email="otra@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    otra_id = client.get("/api/users/me",
                         headers=auth(login_token(client, "otra@uni.edu", "secret123"))).json()["id"]
    session.add(ReservationModel(work_id=work["id"], user_id=otra_id,
                                 status="pending", created_at=datetime.now()))
    session.commit()

    response = client.post(f"/api/loans/{loan['id']}/renew", headers=auth(biblio))
    assert response.status_code == 409
    assert "reservas" in response.json()["detail"].lower()
