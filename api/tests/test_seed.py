"""Verificación del seed de demostración (tarea 9.1)."""
from datetime import datetime

from sqlalchemy import select

from scripts.seed import seed
from src.domain.entities import Role
from src.infrastructure.models import LoanModel, ReservationModel
from src.infrastructure.security import Pbkdf2PasswordHasher
from src.infrastructure.user_repository import SqlUserRepository


def test_seed_runs_clean_on_fresh_database(session):
    # `session` es una base nueva en memoria con las tablas creadas
    summary = seed(session)

    assert summary["skipped"] is False
    assert summary == {
        "skipped": False,
        "users": 4,
        "works": 4,
        "copies": 5,
        "loans": 3,
        "reservations": 3,
    }


def test_seed_creates_users_of_every_type_with_working_passwords(session):
    seed(session)
    users = SqlUserRepository(session).list_all()

    assert {u.user_type.value for u in users} == {"alumno", "docente", "staff"}
    assert any(u.role == Role.BIBLIOTECARIO for u in users)
    # las contraseñas del seed permiten iniciar sesión
    hasher = Pbkdf2PasswordHasher()
    for user in users:
        assert hasher.verify("secret123", user.password_hash)


def test_seed_loads_loans_in_several_states(session):
    seed(session)
    now = datetime.now()
    loans = session.execute(select(LoanModel)).scalars().all()

    assert any(l.returned_at is None and l.due_at > now for l in loans)   # activo
    assert any(l.returned_at is None and l.due_at < now for l in loans)   # vencido
    assert any(l.returned_at is not None for l in loans)                  # devuelto


def test_seed_loads_reservations_pending_ready_and_completed(session):
    seed(session)
    reservations = session.execute(select(ReservationModel)).scalars().all()

    assert {r.status for r in reservations} == {"pending", "ready", "completed"}
    ready = next(r for r in reservations if r.status == "ready")
    assert ready.copy_id is not None      # ejemplar apartado
    assert ready.ready_until is not None  # con fecha límite de recogida


def test_seed_is_idempotent(session):
    first = seed(session)
    second = seed(session)

    assert first["skipped"] is False
    assert second == {"skipped": True}
    # no duplica usuarios
    users = SqlUserRepository(session).list_all()
    assert len(users) == first["users"]
