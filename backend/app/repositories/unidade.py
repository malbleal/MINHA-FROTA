"""Acesso a dados da unidade."""
from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.unidade import Unidade


class UnidadeRepositorio:
    """Consultas da tabela unidade."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, unidade_id: int) -> Unidade | None:
        return self.db.get(Unidade, unidade_id)

    def listar(self, *, ativo: bool | None = None) -> Sequence[Unidade]:
        consulta = select(Unidade)
        if ativo is not None:
            consulta = consulta.where(Unidade.ativo.is_(ativo))
        consulta = consulta.order_by(Unidade.nome)
        return self.db.execute(consulta).scalars().all()