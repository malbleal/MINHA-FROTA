"""remover unidade

Revision ID: c4f1a8e2b7d9
Revises: 7b3e9c1a4d52
Create Date: 2026-12-26 10:00:00.000000-03:00
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4f1a8e2b7d9"
down_revision: str | None = "7b3e9c1a4d52"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABELA = "unidade"
COLUNA = "unidade_id"
TABELAS_COM_COLUNA = ("motorista", "usuario", "veiculo")


def upgrade() -> None:
    """Remove unidade_id das tres tabelas e apaga a tabela unidade."""
    ligacao = op.get_bind()

    for tabela in TABELAS_COM_COLUNA:
        colunas = {coluna["name"] for coluna in sa.inspect(ligacao).get_columns(tabela)}
        if COLUNA in colunas:
            op.drop_column(tabela, COLUNA)

    if TABELA in sa.inspect(ligacao).get_table_names():
        op.drop_table(TABELA)


def downgrade() -> None:
    """Recria a estrutura de unidade. Os dados apagados nao voltam."""
    ligacao = op.get_bind()

    if TABELA not in sa.inspect(ligacao).get_table_names():
        op.create_table(
            TABELA,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=120), nullable=False),
            sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            sa.Column("atualizado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
            sa.PrimaryKeyConstraint("id"),
        )

    for tabela in TABELAS_COM_COLUNA:
        colunas = {coluna["name"] for coluna in sa.inspect(ligacao).get_columns(tabela)}
        if COLUNA not in colunas:
            op.add_column(tabela, sa.Column(COLUNA, sa.Integer(), nullable=True))
            op.create_foreign_key(None, tabela, TABELA, [COLUNA], ["id"])

    op.create_index("ix_usuario_unidade_id", "usuario", ["unidade_id"], unique=False)
    op.create_index("ix_veiculo_unidade_id", "veiculo", ["unidade_id"], unique=False)