"""Destinos da solicitacao: catalogo do administrador e snapshot na movimentacao.

Revision ID: e5b2a7c8d4f9
Revises: c8f4a2b6d9e1
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "e5b2a7c8d4f9"
down_revision = "c8f4a2b6d9e1"
branch_labels = None
depends_on = None

DESTINOS_INICIAIS = [
    "Loja 01",
    "Loja 02",
    "Loja 03",
    "Loja 04",
    "Loja 05",
    "Loja 06",
    "Outros",
]


def upgrade() -> None:
    op.create_table(
        "destino",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("nome", name="uq_destino_nome"),
    )
    op.create_table(
        "movimentacao_destino",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "movimentacao_id",
            sa.Integer(),
            sa.ForeignKey("movimentacao.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index(
        "ix_movimentacao_destino_movimentacao_id",
        "movimentacao_destino",
        ["movimentacao_id"],
    )

    catalogo = sa.table("destino", sa.column("nome", sa.String))
    op.bulk_insert(catalogo, [{"nome": nome} for nome in DESTINOS_INICIAIS])


def downgrade() -> None:
    op.drop_index(
        "ix_movimentacao_destino_movimentacao_id",
        table_name="movimentacao_destino",
    )
    op.drop_table("movimentacao_destino")
    op.drop_table("destino")