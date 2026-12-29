"""adiciona status recusada

Revision ID: d7c3a9f1e5b8
Revises: c4f1a8e2b7d9
Create Date: 2026-12-28 10:30:00.000000-03:00

Substitui o CHECK da coluna status da tabela movimentacao para aceitar
tambem o valor 'recusada'. O CHECK e localizado pelo uso da coluna
(pg_constraint + pg_attribute) e manipulado por SQL direto: a camada de
operacoes do Alembic reexpande nomes pela naming convention do projeto
e geraria um nome duplicado, como ck_movimentacao_ck_movimentacao_status_movimentacao.
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d7c3a9f1e5b8"
down_revision: str | None = "c4f1a8e2b7d9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STATUS_ANTES = ("reservada", "em_uso", "encerrada", "cancelada")
STATUS_NOVO = ("reservada", "em_uso", "encerrada", "cancelada", "recusada")
NOME_FALLBACK = "ck_movimentacao_status_movimentacao"

_CONSULTA = sa.text(
    "SELECT c.conname "
    "FROM pg_constraint AS c "
    "JOIN pg_attribute AS a "
    "  ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey) "
    "WHERE c.conrelid = 'movimentacao'::regclass "
    "  AND c.contype = 'c' "
    "  AND a.attname = 'status' "
    "ORDER BY c.conname"
)


def _checks_da_coluna_status() -> list[str]:
    """Nomes de todo CHECK da tabela movimentacao que usa a coluna status."""
    linhas = op.get_bind().execute(_CONSULTA).fetchall()
    return [linha[0] for linha in linhas]


def _troca_check(valores: tuple[str, ...]) -> None:
    """Recria o CHECK da coluna status com os valores informados, por SQL direto.

    Mantem o nome do CHECK encontrado no banco; se nao houver nenhum,
    cria com NOME_FALLBACK.
    """
    condicao = "status IN (" + ", ".join(f"'{valor}'" for valor in valores) + ")"
    nomes = _checks_da_coluna_status()
    for nome in nomes:
        op.execute(f'ALTER TABLE movimentacao DROP CONSTRAINT "{nome}"')
    nome_final = nomes[0] if nomes else NOME_FALLBACK
    op.execute(
        f'ALTER TABLE movimentacao ADD CONSTRAINT "{nome_final}" CHECK ({condicao})'
    )


def upgrade() -> None:
    _troca_check(STATUS_NOVO)


def downgrade() -> None:
    _troca_check(STATUS_ANTES)