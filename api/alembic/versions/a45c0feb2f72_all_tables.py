"""all tables

Revision ID: a45c0feb2f72
Revises: 
Create Date: 2026-11-27 20:36:45.484927

"""
from typing import Sequence, Union
import sys
from pathlib import Path

from alembic import op
import sqlalchemy as sa

# Raíz de api/ para importar los modelos (fuente de verdad del esquema)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.infrastructure import models  # noqa: E402,F401  # registra las tablas
from src.infrastructure.database import Base  # noqa: E402


# revision identifiers, used by Alembic.
revision: str = 'a45c0feb2f72'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    Revisión inicial: crea todas las tablas a partir de los modelos ORM
    (el autogenerado original corrió sin los modelos importados y dejó
    esta revisión vacía).
    """
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    """Downgrade schema."""
    Base.metadata.drop_all(bind=op.get_bind())
