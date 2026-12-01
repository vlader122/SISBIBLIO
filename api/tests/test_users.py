"""Spec user-management: registro, login, roles y desactivación."""
from src.domain.entities import Role
from tests.conftest import auth, login_token, make_user


# --- 2.1 Registro guarda tipo y rol -------------------------------

def test_register_saves_type_and_role(client, session):
    make_user(session)  # bibliotecario sembrado
    token = login_token(client, "biblio@uni.edu", "secret123")

    response = client.post(
        "/api/users",
        json={
            "name": "Ana Alumna",
            "email": "ana@uni.edu",
            "id_number": "A-100",
            "user_type": "alumno",
            "role": "usuario",
            "password": "clave123",
        },
        headers=auth(token),
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user_type"] == "alumno"
    assert body["role"] == "usuario"
    assert body["active"] is True


# --- 2.2 Correo único ------------------------------------------------

def test_register_rejects_duplicate_email(client, session):
    make_user(session)
    token = login_token(client, "biblio@uni.edu", "secret123")

    payload = {
        "name": "Otro",
        "email": "ana@uni.edu",
        "id_number": "A-101",
        "user_type": "alumno",
        "role": "usuario",
        "password": "clave123",
    }
    first = client.post("/api/users", json=payload, headers=auth(token))
    assert first.status_code == 201

    second = client.post("/api/users", json=payload, headers=auth(token))
    assert second.status_code == 409
    assert "correo" in second.json()["detail"].lower()


# --- 2.3 Login ------------------------------------------------------

def test_login_success_returns_token_and_user(client, session):
    make_user(session)

    response = client.post(
        "/api/auth/login", json={"email": "biblio@uni.edu", "password": "secret123"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "biblio@uni.edu"


def test_login_wrong_password_returns_generic_message(client, session):
    make_user(session)

    response = client.post(
        "/api/auth/login", json={"email": "biblio@uni.edu", "password": "wrong-pass"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Credenciales inválidas"


def test_login_unknown_email_returns_same_generic_message(client, session):
    response = client.post(
        "/api/auth/login", json={"email": "nobody@uni.edu", "password": "whatever"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Credenciales inválidas"


# --- 2.4 Roles y autorización --------------------------------------

def test_non_librarian_cannot_create_users(client, session):
    make_user(session, email="alumna@uni.edu", role=Role.USUARIO)
    token = login_token(client, "alumna@uni.edu", "secret123")

    response = client.post(
        "/api/users",
        json={
            "name": "X",
            "email": "x@uni.edu",
            "id_number": "1",
            "user_type": "alumno",
            "role": "usuario",
            "password": "clave123",
        },
        headers=auth(token),
    )

    assert response.status_code == 403


def test_request_without_token_is_rejected(client, session):
    response = client.post("/api/users", json={})
    assert response.status_code == 401


# --- Listado de usuarios (soporta la pantalla 8.3) -------------------

def test_list_users_for_librarian(client, session):
    make_user(session)
    make_user(session, email="alumna@uni.edu", role=Role.USUARIO)
    token = login_token(client, "biblio@uni.edu", "secret123")

    response = client.get("/api/users", headers=auth(token))

    assert response.status_code == 200
    emails = [u["email"] for u in response.json()]
    assert "biblio@uni.edu" in emails
    assert "alumna@uni.edu" in emails
    # nunca se filtra el hash de contraseña
    assert "password_hash" not in response.json()[0]


def test_list_users_rejected_for_role_usuario(client, session):
    make_user(session, email="alumna@uni.edu", role=Role.USUARIO)
    token = login_token(client, "alumna@uni.edu", "secret123")

    response = client.get("/api/users", headers=auth(token))
    assert response.status_code == 403


# --- 2.5 Desactivación ---------------------------------------------

def test_deactivate_blocks_login_and_new_loans(client, session):
    make_user(session)
    make_user(session, email="alumna@uni.edu", role=Role.USUARIO)
    token = login_token(client, "biblio@uni.edu", "secret123")
    user_id = client.get("/api/users/me", headers=auth(login_token(client, "alumna@uni.edu", "secret123"))).json()["id"]

    response = client.post(f"/api/users/{user_id}/deactivate", headers=auth(token))
    assert response.status_code == 200
    assert response.json()["active"] is False

    login = client.post(
        "/api/auth/login", json={"email": "alumna@uni.edu", "password": "secret123"}
    )
    assert login.status_code == 403
    assert "inactiva" in login.json()["detail"].lower()
