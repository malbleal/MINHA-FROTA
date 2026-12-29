"""novo fluxo de movimentacao e perfil solicitante

Revision ID: c8f4a2b6d9e1
Revises: b3e7d4a9c2f6
Create Date: 2026-12-29 15:30:00

"""
from alembic import op

revision = "c8f4a2b6d9e1"
down_revision = "b3e7d4a9c2f6"
branch_labels = None
depends_on = None

STATUS_NOVOS = (
    "('pendente', 'aprovada', 'ativo', 'aguardando_entrega', "
    "'entregue', 'recusada', 'cancelada')"
)


def upgrade() -> None:
    op.execute(
        "ALTER TABLE usuario DROP CONSTRAINT IF EXISTS ck_usuario_perfil_usuario"
    )
    op.execute(
        "UPDATE usuario SET perfil = 'solicitante' WHERE perfil = 'motorista'"
    )
    op.execute(
        "ALTER TABLE usuario ADD CONSTRAINT ck_usuario_perfil_usuario "
        "CHECK (perfil::text IN ('administrador', 'gestor', 'portaria', 'solicitante'))"
    )

    op.execute(
        "ALTER TABLE movimentacao DROP CONSTRAINT "
        "IF EXISTS ck_movimentacao_status_movimentacao"
    )
    op.execute("UPDATE movimentacao SET status = 'pendente' WHERE status = 'reservada'")
    op.execute("UPDATE movimentacao SET status = 'ativo' WHERE status = 'em_uso'")
    op.execute("UPDATE movimentacao SET status = 'entregue' WHERE status = 'encerrada'")
    op.execute(
        "ALTER TABLE movimentacao ADD CONSTRAINT ck_movimentacao_status_movimentacao "
        f"CHECK (status::text IN {STATUS_NOVOS})"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE movimentacao DROP CONSTRAINT "
        "IF EXISTS ck_movimentacao_status_movimentacao"
    )
    op.execute(
        "UPDATE movimentacao SET status = 'encerrada' "
        "WHERE status IN ('entregue', 'aguardando_entrega')"
    )
    op.execute("UPDATE movimentacao SET status = 'em_uso' WHERE status = 'ativo'")
    op.execute(
        "UPDATE movimentacao SET status = 'reservada' "
        "WHERE status IN ('pendente', 'aprovada')"
    )
    op.execute(
        "ALTER TABLE movimentacao ADD CONSTRAINT ck_movimentacao_status_movimentacao "
        "CHECK (status::text IN ('reservada', 'em_uso', 'encerrada', 'cancelada', 'recusada'))"
    )

    op.execute(
        "ALTER TABLE usuario DROP CONSTRAINT IF EXISTS ck_usuario_perfil_usuario"
    )
    op.execute(
        "UPDATE usuario SET perfil = 'motorista' WHERE perfil = 'solicitante'"
    )
    op.execute(
        "ALTER TABLE usuario ADD CONSTRAINT ck_usuario_perfil_usuario "
        "CHECK (perfil::text IN ('administrador', 'gestor', 'portaria', 'motorista'))"
    )