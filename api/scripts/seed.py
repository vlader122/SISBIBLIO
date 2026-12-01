"""Seed de datos de demostración (design D6 — "Datos de ejemplo").

Ejecución desde ``api/``::

    python -m scripts.seed

Sobre una base nueva (tras ``alembic upgrade head``) carga obras,
ejemplares, usuarios de cada tipo, préstamos en varios estados
(activo, vencido, devuelto) y reservas en los estados pendiente,
lista para recoger y completada.

Es idempotente: si la base ya tiene usuarios, no vuelve a cargar nada.
"""
from datetime import datetime, timedelta

from src.domain.entities import (
    Copy,
    CopyStatus,
    Loan,
    Reservation,
    ReservationStatus,
    Role,
    User,
    UserType,
)
from src.infrastructure.catalog_repositories import SqlCopyRepository, SqlWorkRepository
from src.infrastructure.loan_repository import SqlLoanRepository
from src.infrastructure.reservation_repository import SqlReservationRepository
from src.infrastructure.security import Pbkdf2PasswordHasher
from src.infrastructure.user_repository import SqlUserRepository
from src.domain.entities import Work

_HASHER = Pbkdf2PasswordHasher()

USERS = [
    ("Biblio Gestor", "biblio@uni.edu", "B-001", UserType.STAFF, Role.BIBLIOTECARIO),
    ("Ana Alumna", "alumna@uni.edu", "A-100", UserType.ALUMNO, Role.USUARIO),
    ("Luis Docente", "docente@uni.edu", "D-200", UserType.DOCENTE, Role.USUARIO),
    ("Rosa Staff", "staff@uni.edu", "S-300", UserType.STAFF, Role.USUARIO),
]

WORKS = [
    Work(title="Cálculo", author="Larson", publisher="McGraw-Hill", year=2018,
         isbn="978-1-305-27184-1", subjects=["Matemáticas", "Cálculo"]),
    Work(title="Química general", author="Pauling", publisher="Freeman", year=2017,
         isbn="978-1-4292-9990-9", subjects=["Química"]),
    Work(title="Historia universal", author="Durante", publisher="Pax", year=2015,
         isbn="", subjects=["Historia"]),
    Work(title="Física universitaria", author="Halliday", publisher="Wiley", year=2020,
         isbn="978-1-118-23072-5", subjects=["Física"]),
]


def seed(session) -> dict:
    """Carga los datos de demostración. Devuelve un resumen de lo creado."""
    users_repo = SqlUserRepository(session)
    if users_repo.list_all():
        return {"skipped": True}  # ya hay datos: no duplicar

    now = datetime.now()
    summary = {"skipped": False}

    # --- Usuarios de cada tipo -------------------------------------
    users: dict[str, User] = {}
    for name, email, id_number, user_type, role in USERS:
        users[email] = users_repo.add(User(
            name=name,
            email=email,
            id_number=id_number,
            user_type=user_type,
            role=role,
            password_hash=_HASHER.hash("secret123"),
        ))
    summary["users"] = len(users)

    # --- Obras y ejemplares ----------------------------------------
    works_repo = SqlWorkRepository(session)
    copies_repo = SqlCopyRepository(session)
    works = [works_repo.add(work) for work in WORKS]
    codes = [["CAL-1", "CAL-2"], ["QUI-1"], ["HIS-1"], ["FIS-1"]]
    copies: dict[str, Copy] = {}
    for work, work_codes in zip(works, codes):
        for code in work_codes:
            copies[code] = copies_repo.add(Copy(work_id=work.id, inventory_code=code))
    summary["works"] = len(works)
    summary["copies"] = len(copies)

    # --- Préstamos en varios estados --------------------------------
    loans_repo = SqlLoanRepository(session)
    alumno, docente = users["alumna@uni.edu"], users["docente@uni.edu"]
    # Activo: CAL-1 prestado a la alumna, vence en el futuro
    loans_repo.add(Loan(
        copy_id=copies["CAL-1"].id, user_id=alumno.id,
        loaned_at=now - timedelta(days=2), due_at=now + timedelta(days=12),
    ))
    # Vencido: CAL-2 prestado al docente, el vencimiento ya pasó
    loans_repo.add(Loan(
        copy_id=copies["CAL-2"].id, user_id=docente.id,
        loaned_at=now - timedelta(days=40), due_at=now - timedelta(days=10),
    ))
    # Devuelto: HIS-1 ya regresó a la estantería
    loans_repo.add(Loan(
        copy_id=copies["HIS-1"].id, user_id=docente.id,
        loaned_at=now - timedelta(days=20), due_at=now + timedelta(days=10),
        returned_at=now - timedelta(days=5),
    ))
    summary["loans"] = 3

    # Estados de ejemplar coherentes con los préstamos
    cal1 = copies_repo.get_by_id(copies["CAL-1"].id)
    cal1.lend()
    copies_repo.save(cal1)
    cal2 = copies_repo.get_by_id(copies["CAL-2"].id)
    cal2.lend()
    copies_repo.save(cal2)

    # --- Reservas: pendiente, lista para recoger, completada ---------
    reservations_repo = SqlReservationRepository(session)
    # Pendiente: la obra "Cálculo" no tiene copias disponibles
    reservations_repo.add(Reservation(
        work_id=works[0].id, user_id=docente.id,
        status=ReservationStatus.PENDING, created_at=now - timedelta(days=1),
    ))
    # Lista para recoger: ejemplar QUI-1 apartado con fecha límite
    reservations_repo.add(Reservation(
        work_id=works[1].id, user_id=alumno.id,
        status=ReservationStatus.READY,
        created_at=now - timedelta(days=2),
        copy_id=copies["QUI-1"].id,
        ready_until=now + timedelta(days=2),
    ))
    qui1 = copies_repo.get_by_id(copies["QUI-1"].id)
    qui1.lend()
    qui1.hold()  # apartado
    copies_repo.save(qui1)
    # Completada: recogida del ejemplar HIS-1 (préstamo ya devuelto)
    reservations_repo.add(Reservation(
        work_id=works[2].id, user_id=docente.id,
        status=ReservationStatus.COMPLETED,
        created_at=now - timedelta(days=25),
        copy_id=copies["HIS-1"].id,
    ))
    summary["reservations"] = 3

    return summary


if __name__ == "__main__":
    from src.infrastructure.database import SessionLocal

    with SessionLocal() as session:
        result = seed(session)
        if result.get("skipped"):
            print("La base ya tiene datos; seed omitido.")
        else:
            print(
                f"Seed completado: {result['users']} usuarios, "
                f"{result['works']} obras, {result['copies']} ejemplares, "
                f"{result['loans']} préstamos, {result['reservations']} reservas."
            )
