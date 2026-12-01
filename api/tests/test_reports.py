"""Spec reports: préstamos activos, vencimientos, ranking y retrasos."""
from datetime import datetime, timedelta

from src.domain.entities import Role, UserType
from src.infrastructure.models import LoanModel
from tests.conftest import auth, login_token, make_user


def make_loan(client, biblio, copy_id, user_id):
    response = client.post(
        "/api/loans", json={"copy_id": copy_id, "user_id": user_id},
        headers=auth(biblio),
    )
    assert response.status_code == 201, response.text
    return response.json()


def setup_reports(client, session):
    """Bibliotecario + 2 alumnos + 2 obras con una copia cada una."""
    make_user(session)
    make_user(session, email="u1@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    make_user(session, email="u2@uni.edu", role=Role.USUARIO, user_type=UserType.ALUMNO)
    biblio = login_token(client, "biblio@uni.edu", "secret123")
    u1 = client.get("/api/users/me",
                    headers=auth(login_token(client, "u1@uni.edu", "secret123"))).json()["id"]
    u2 = client.get("/api/users/me",
                    headers=auth(login_token(client, "u2@uni.edu", "secret123"))).json()["id"]

    def new_copy(title, code):
        work = client.post("/api/works", json={"title": title, "author": "Doe"},
                           headers=auth(biblio)).json()
        copy = client.post(f"/api/works/{work['id']}/copies",
                           json={"inventory_code": code},
                           headers=auth(biblio)).json()
        return work, copy

    work_a, copy_a = new_copy("Álgebra", "REP-A")
    work_b, copy_b = new_copy("Química", "REP-B")
    work_c, copy_c = new_copy("Física", "REP-C")
    return {
        "biblio": biblio, "u1": u1, "u2": u2,
        "work_a": work_a, "copy_a": copy_a,
        "work_b": work_b, "copy_b": copy_b,
        "work_c": work_c, "copy_c": copy_c,
    }


def set_due(session, loan_id, due_at):
    row = session.get(LoanModel, loan_id)
    row.due_at = due_at
    session.commit()


def set_loaned_at(session, loan_id, loaned_at):
    row = session.get(LoanModel, loan_id)
    row.loaned_at = loaned_at
    session.commit()


# --- 7.1 Préstamos activos con filtros --------------------------------

def test_active_loans_report_lists_copy_user_and_due_date(client, session):
    s = setup_reports(client, session)
    loan = make_loan(client, s["biblio"], s["copy_a"]["id"], s["u1"])

    response = client.get("/api/reports/active-loans", headers=auth(s["biblio"]))

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["inventory_code"] == "REP-A"
    assert rows[0]["work_title"] == "Álgebra"
    assert rows[0]["user_name"] == "Test User"
    assert rows[0]["due_at"] is not None
    assert rows[0]["loan_id"] == loan["id"]


def test_active_loans_filters_by_user_and_due_date(client, session):
    s = setup_reports(client, session)
    loan1 = make_loan(client, s["biblio"], s["copy_a"]["id"], s["u1"])
    make_loan(client, s["biblio"], s["copy_b"]["id"], s["u2"])
    set_due(session, loan1["id"], datetime.now() + timedelta(days=2))

    by_user = client.get("/api/reports/active-loans",
                         params={"user_id": s["u1"]},
                         headers=auth(s["biblio"])).json()
    assert [r["inventory_code"] for r in by_user] == ["REP-A"]

    by_due = client.get(
        "/api/reports/active-loans",
        params={"due_before": (datetime.now() + timedelta(days=7)).isoformat()},
        headers=auth(s["biblio"]),
    ).json()
    assert [r["inventory_code"] for r in by_due] == ["REP-A"]
    assert len(by_due) == 1


# --- 7.2 Vencidos y próximas a vencir en rango ------------------------

def test_due_dates_report_separates_overdue_from_upcoming(client, session):
    s = setup_reports(client, session)
    overdue_loan = make_loan(client, s["biblio"], s["copy_a"]["id"], s["u1"])
    upcoming_loan = make_loan(client, s["biblio"], s["copy_b"]["id"], s["u2"])
    set_due(session, overdue_loan["id"], datetime.now() - timedelta(days=1))

    end = (datetime.now() + timedelta(days=30)).date().isoformat()
    response = client.get("/api/reports/due-dates", params={"end": end},
                          headers=auth(s["biblio"]))

    assert response.status_code == 200
    body = response.json()
    assert [r["loan_id"] for r in body["overdue"]] == [overdue_loan["id"]]
    assert all(r["overdue"] for r in body["overdue"])
    assert [r["loan_id"] for r in body["upcoming"]] == [upcoming_loan["id"]]
    assert not any(r["overdue"] for r in body["upcoming"])


# --- 7.3 Material más prestado por rango ------------------------------

def test_most_loaned_report_orders_by_count(client, session):
    s = setup_reports(client, session)
    copy_a2 = client.post(f"/api/works/{s['work_a']['id']}/copies",
                          json={"inventory_code": "REP-A2"},
                          headers=auth(s["biblio"])).json()
    # Álgebra: 2 préstamos (uno ya devuelto), Química: 1
    make_loan(client, s["biblio"], s["copy_a"]["id"], s["u1"])
    loan2 = make_loan(client, s["biblio"], copy_a2["id"], s["u2"])
    client.post(f"/api/loans/{loan2['id']}/return", headers=auth(s["biblio"]))
    make_loan(client, s["biblio"], s["copy_b"]["id"], s["u1"])

    today = datetime.now().date()
    response = client.get(
        "/api/reports/most-loaned",
        params={"start": (today - timedelta(days=7)).isoformat(),
                "end": today.isoformat()},
        headers=auth(s["biblio"]),
    )

    assert response.status_code == 200
    ranked = response.json()
    assert [(r["title"], r["loan_count"]) for r in ranked] == [
        ("Álgebra", 2),
        ("Química", 1),
    ]


def test_most_loaned_report_excludes_loans_outside_range(client, session):
    s = setup_reports(client, session)
    loan = make_loan(client, s["biblio"], s["copy_a"]["id"], s["u1"])
    set_loaned_at(session, loan["id"], datetime.now() - timedelta(days=60))

    today = datetime.now().date()
    response = client.get(
        "/api/reports/most-loaned",
        params={"start": (today - timedelta(days=7)).isoformat(),
                "end": today.isoformat()},
        headers=auth(s["biblio"]),
    )

    assert response.json() == []


# --- 7.4 Usuarios con retrasos + restricción de rol -------------------

def test_overdue_users_report_counts_per_user(client, session):
    s = setup_reports(client, session)
    loan1 = make_loan(client, s["biblio"], s["copy_a"]["id"], s["u1"])
    loan2 = make_loan(client, s["biblio"], s["copy_b"]["id"], s["u1"])
    make_loan(client, s["biblio"], s["copy_c"]["id"], s["u2"])
    set_due(session, loan1["id"], datetime.now() - timedelta(days=2))
    set_due(session, loan2["id"], datetime.now() - timedelta(days=1))

    response = client.get("/api/reports/overdue-users", headers=auth(s["biblio"]))

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1  # solo u1 tiene préstamos vencidos
    assert rows[0]["user_id"] == s["u1"]
    assert rows[0]["overdue_count"] == 2
    assert rows[0]["email"] == "u1@uni.edu"


def test_reports_reject_role_usuario_with_403(client, session):
    s = setup_reports(client, session)
    t1 = login_token(client, "u1@uni.edu", "secret123")
    today = datetime.now().date()
    endpoints = [
        ("/api/reports/active-loans", {}),
        ("/api/reports/due-dates", {"end": today.isoformat()}),
        ("/api/reports/most-loaned",
         {"start": today.isoformat(), "end": today.isoformat()}),
        ("/api/reports/overdue-users", {}),
    ]

    for path, params in endpoints:
        response = client.get(path, params=params, headers=auth(t1))
        assert response.status_code == 403, f"{path}: {response.status_code}"

    # sin sesión también se deniega
    assert client.get("/api/reports/overdue-users").status_code == 401
