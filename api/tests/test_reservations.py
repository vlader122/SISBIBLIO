"""Spec reservations: reserva, cola FIFO, recogida, caducidad y cancelación."""
from datetime import datetime, timedelta

from src.domain.entities import Role, UserType
from src.infrastructure.models import LoanLimitModel, LoanModel, ReservationModel
from src.infrastructure.reservation_repository import SqlReservationRepository
from src.infrastructure.settings_repository import SqlSettingsRepository
from tests.conftest import auth, login_token, make_user


def setup_queue(client, session, *, copies=1):
    """Bibliotecario + 2 usuarios + obra con N copias TODAS prestadas."""
    make_user(session)
    make_user(session, email="u1@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    make_user(session, email="u2@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    biblio = login_token(client, "biblio@uni.edu", "secret123")
    work = client.post("/api/works", json={"title": "Química", "author": "Pauling"},
                       headers=auth(biblio)).json()
    copy_ids = []
    for i in range(copies):
        copy = client.post(
            f"/api/works/{work['id']}/copies",
            json={"inventory_code": f"Q-{i}"}, headers=auth(biblio),
        ).json()
        copy_ids.append(copy["id"])
    u1 = client.get("/api/users/me",
                    headers=auth(login_token(client, "u1@uni.edu", "secret123"))).json()["id"]
    u2 = client.get("/api/users/me",
                    headers=auth(login_token(client, "u2@uni.edu", "secret123"))).json()["id"]
    # Prestar todas las copias a u2 para que no quede ninguna disponible
    for cid in copy_ids:
        r = client.post("/api/loans", json={"copy_id": cid, "user_id": u2},
                        headers=auth(biblio))
        assert r.status_code == 201, r.text
    return biblio, work, copy_ids, u1, u2


# --- 5.1 Entidad y configuración persisten ---------------------------

def test_reservation_entity_persists(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    created = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1))
    assert created.status_code == 201, created.text
    rid = created.json()["id"]

    stored = SqlReservationRepository(session).get_by_id(rid)
    assert stored is not None
    assert stored.status.value == "pending"
    assert stored.work_id == work["id"]
    assert stored.user_id == u1


def test_pickup_days_setting_persists_and_is_read(client, session):
    settings = SqlSettingsRepository(session)
    assert settings.get("pickup_days", "3") == "3"  # default

    settings.set("pickup_days", "7")
    assert SqlSettingsRepository(session).get("pickup_days", "3") == "7"


# --- 5.2 Reservar sin copias disponibles (4 escenarios) --------------

def test_reserve_when_no_copies_available(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")

    response = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1))

    assert response.status_code == 201
    assert response.json()["status"] == "pending"


def test_reserve_rejected_when_copy_available(client, session):
    make_user(session)
    make_user(session, email="u1@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    biblio = login_token(client, "biblio@uni.edu", "secret123")
    work = client.post("/api/works", json={"title": "Libre", "author": "X"},
                       headers=auth(biblio)).json()
    client.post(f"/api/works/{work['id']}/copies", json={"inventory_code": "L-1"},
                headers=auth(biblio))
    t1 = login_token(client, "u1@uni.edu", "secret123")

    response = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1))

    assert response.status_code == 409
    assert "disponible" in response.json()["detail"].lower()


def test_duplicate_reservation_rejected(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1))

    again = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1))

    assert again.status_code == 409
    assert "ya tienes una reserva" in again.json()["detail"].lower()


def test_reserve_requires_session(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)

    response = client.post(f"/api/works/{work['id']}/reserve")

    assert response.status_code == 401


# --- 5.3 Apartado FIFO al devolver -----------------------------------

def test_return_holds_copy_for_oldest_reservation(client, session):
    from src.infrastructure.models import ReservationModel
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    t2 = login_token(client, "u2@uni.edu", "secret123")

    # u2 ya no puede reservar (él tiene los préstamos... puede: no hay copias)
    r1 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()
    r2 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t2)).json()
    assert r1["id"] != r2["id"]

    # Devolver la copia: debe apartarse para la reserva más antigua
    loans = session.query(LoanModel).all()
    loan = next(l for l in loans if l.copy_id == copy_ids[0])
    returned = client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))
    assert returned.status_code == 200

    detail = client.get(f"/api/works/{work['id']}").json()
    copy = next(c for c in detail["copies"] if c["id"] == copy_ids[0])
    assert copy["status"] == "reserved"  # apartado, no disponible

    # La más antigua (r1) queda "lista para recoger" con fecha límite
    stored1 = SqlReservationRepository(session).get_by_id(r1["id"])
    stored2 = SqlReservationRepository(session).get_by_id(r2["id"])
    assert stored1.status.value == "ready"
    assert stored1.ready_until is not None
    assert stored2.status.value == "pending"  # sigue en cola


def test_return_without_reservations_frees_copy(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    loan = session.query(LoanModel).first()

    returned = client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))
    assert returned.status_code == 200

    detail = client.get(f"/api/works/{work['id']}").json()
    assert all(c["status"] == "available" for c in detail["copies"])


# --- 5.4 Recoger la reserva la completa ------------------------------

def test_pickup_completes_reservation_and_creates_loan(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    rid = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()["id"]
    loan = session.query(LoanModel).first()
    client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))  # aparta para u1

    response = client.post(f"/api/reservations/{rid}/pickup", headers=auth(biblio))

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "completed"
    detail = client.get(f"/api/works/{work['id']}").json()
    copy = next(c for c in detail["copies"] if c["id"] == copy_ids[0])
    assert copy["status"] == "loaned"  # el préstamo se creó


def test_pickup_rejected_with_overdue_loan(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    # u1 tiene un préstamo vencido de otra obra
    other = client.post("/api/works", json={"title": "Otra", "author": "Y"},
                        headers=auth(biblio)).json()
    oc = client.post(f"/api/works/{other['id']}/copies",
                     json={"inventory_code": "O-1"}, headers=auth(biblio)).json()
    client.post("/api/loans", json={"copy_id": oc["id"], "user_id": u1},
                headers=auth(biblio))
    old_loan = session.query(LoanModel).filter(LoanModel.user_id == u1).first()
    old_loan.due_at = datetime.now() - timedelta(days=1)
    session.commit()

    rid = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()["id"]
    loan = session.query(LoanModel).filter(LoanModel.copy_id == copy_ids[0]).first()
    client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))

    response = client.post(f"/api/reservations/{rid}/pickup", headers=auth(biblio))
    assert response.status_code == 409
    assert "pendiente por devolver" in response.json()["detail"].lower()


def test_pickup_rejected_when_user_at_loan_limit(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    session.add(LoanLimitModel(user_type="alumno", max_loans=1, max_renewals=1, loan_days=14))
    session.commit()
    t1 = login_token(client, "u1@uni.edu", "secret123")
    # u1 ya tiene 1 préstamo activo (su límite)
    other = client.post("/api/works", json={"title": "Otra2", "author": "Z"},
                        headers=auth(biblio)).json()
    oc = client.post(f"/api/works/{other['id']}/copies",
                     json={"inventory_code": "O-2"}, headers=auth(biblio)).json()
    client.post("/api/loans", json={"copy_id": oc["id"], "user_id": u1},
                headers=auth(biblio))

    rid = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()["id"]
    loan = session.query(LoanModel).filter(LoanModel.copy_id == copy_ids[0]).first()
    client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))

    response = client.post(f"/api/reservations/{rid}/pickup", headers=auth(biblio))
    assert response.status_code == 409
    assert "límite" in response.json()["detail"].lower()


# --- 5.5 Caducidad y reasignación ------------------------------------

def test_overdue_reservation_expires_and_reassigns_to_next(client, session):
    from src.infrastructure.models import ReservationModel
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    t2 = login_token(client, "u2@uni.edu", "secret123")
    r1 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()
    r2 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t2)).json()
    loan = session.query(LoanModel).filter(LoanModel.copy_id == copy_ids[0]).first()
    client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))  # r1 -> ready

    # Pasar la ventana de recogida de r1
    row = session.get(ReservationModel, r1["id"])
    row.ready_until = datetime.now() - timedelta(minutes=1)
    session.commit()

    portal = client.get("/api/reservations", headers=auth(t1)).json()
    assert next(x for x in portal if x["id"] == r1["id"])["status"] == "expired"

    # r2 hereda el ejemplar y queda "lista para recoger"
    stored2 = SqlReservationRepository(session).get_by_id(r2["id"])
    assert stored2.status.value == "ready"
    assert stored2.copy_id == copy_ids[0]
    detail = client.get(f"/api/works/{work['id']}").json()
    copy = next(c for c in detail["copies"] if c["id"] == copy_ids[0])
    assert copy["status"] == "reserved"


def test_expiration_without_queue_releases_copy(client, session):
    from src.infrastructure.models import ReservationModel
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    r1 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()
    loan = session.query(LoanModel).filter(LoanModel.copy_id == copy_ids[0]).first()
    client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))

    row = session.get(ReservationModel, r1["id"])
    row.ready_until = datetime.now() - timedelta(days=10)
    session.commit()

    client.get("/api/reservations", headers=auth(t1))  # barrido

    stored = SqlReservationRepository(session).get_by_id(r1["id"])
    assert stored.status.value == "expired"
    detail = client.get(f"/api/works/{work['id']}").json()
    copy = next(c for c in detail["copies"] if c["id"] == copy_ids[0])
    assert copy["status"] == "available"  # sin cola: liberado


# --- 5.6 Cancelación ---------------------------------------------------

def test_cancel_pending_reservation(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    rid = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()["id"]

    response = client.post(f"/api/reservations/{rid}/cancel", headers=auth(t1))

    assert response.status_code == 200
    assert response.json()["status"] == "canceled"
    # Ya no cuenta como activa: puede reservar de nuevo
    again = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1))
    assert again.status_code == 201


def test_cancel_ready_reassigns_copy_to_next(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    t2 = login_token(client, "u2@uni.edu", "secret123")
    r1 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()
    r2 = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t2)).json()
    loan = session.query(LoanModel).filter(LoanModel.copy_id == copy_ids[0]).first()
    client.post(f"/api/loans/{loan.id}/return", headers=auth(biblio))  # r1 -> ready

    response = client.post(f"/api/reservations/{r1['id']}/cancel", headers=auth(t1))
    assert response.status_code == 200
    assert response.json()["status"] == "canceled"

    # El ejemplar pasa a la siguiente de la cola (r2)
    stored2 = SqlReservationRepository(session).get_by_id(r2["id"])
    assert stored2.status.value == "ready"
    assert stored2.copy_id == copy_ids[0]


def test_cannot_cancel_someone_elses_reservation(client, session):
    biblio, work, copy_ids, u1, u2 = setup_queue(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    t2 = login_token(client, "u2@uni.edu", "secret123")
    rid = client.post(f"/api/works/{work['id']}/reserve", headers=auth(t1)).json()["id"]

    response = client.post(f"/api/reservations/{rid}/cancel", headers=auth(t2))
    assert response.status_code == 403
