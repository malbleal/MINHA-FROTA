"""tipos de ocorrencia e posto opcional

Revision ID: 7b3e9c1a4d52
Revises: 02217344b898
Create Date: 2026-12-24 09:00:00.000000-03:00
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "7b3e9c1a4d52"
down_revision: str | None = "02217344b898"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONSTRAINT = "ck_ocorrencia_tipo_ocorrencia"
TIPOS_NOVOS = "('arranhao', 'batida_leve', 'batida_grave', 'outro')"
TIPOS_ANTIGOS = "('avaria', 'mecanica', 'eletrica', 'sinistro', 'outro')"


def upgrade() -> None:
    op.execute(f"ALTER TABLE ocorrencia DROP CONSTRAINT IF EXISTS {CONSTRAINT}")
    op.execute(
        f"UPDATE ocorrencia SET tipo = 'outro' WHERE tipo NOT IN {TIPOS_NOVOS}"
    )
    op.execute(
        f"ALTER TABLE ocorrencia ADD CONSTRAINT {CONSTRAINT} "
        f"CHECK (tipo IN {TIPOS_NOVOS})"
    )
    op.alter_column(
        "abastecimento",
        "posto",
        existing_type=sa.String(length=120),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "abastecimento",
        "posto",
        existing_type=sa.String(length=120),
        nullable=False,
    )
    op.execute(f"ALTER TABLE ocorrencia DROP CONSTRAINT IF EXISTS {CONSTRAINT}")
    op.execute(
        f"UPDATE ocorrencia SET tipo = 'outro' WHERE tipo NOT IN {TIPOS_ANTIGOS}"
    )
    op.execute(
        f"ALTER TABLE ocorrencia ADD CONSTRAINT {CONSTRAINT} "
        f"CHECK (tipo IN {TIPOS_ANTIGOS})"
    )