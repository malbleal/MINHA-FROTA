"""adiciona leitura_hodometro e semeia o valor atual de cada veiculo

Revision ID: b3e7d4a9c2f6
Revises: d7c3a9f1e5b8
Create Date: 2026-12-29 11:40:00

"""
from alembic import op

revision = "b3e7d4a9c2f6"
down_revision = "d7c3a9f1e5b8"
branch_labels = None
depends_on = None

CRIAR_TABELA = """
CREATE TABLE IF NOT EXISTS leitura_hodometro (
    id SERIAL PRIMARY KEY,
    veiculo_id INTEGER NOT NULL REFERENCES veiculo (id),
    hodometro INTEGER NOT NULL,
    origem VARCHAR(20) NOT NULL,
    usuario_id INTEGER,
    registrado_em TIMESTAMP NOT NULL DEFAULT now()
)
"""

CRIAR_INDICE = """
CREATE INDEX IF NOT EXISTS idx_leitura_hodometro_veiculo
    ON leitura_hodometro (veiculo_id)
"""

SEMEAR_CADASTRO = """
INSERT INTO leitura_hodometro (veiculo_id, hodometro, origem)
SELECT v.id, v.hodometro_atual, 'cadastro'
FROM veiculo v
WHERE NOT EXISTS (SELECT 1 FROM leitura_hodometro)
"""


def upgrade() -> None:
    op.execute(CRIAR_TABELA)
    op.execute(CRIAR_INDICE)
    op.execute(SEMEAR_CADASTRO)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS leitura_hodometro")