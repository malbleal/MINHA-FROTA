"""Acesso a dados da vistoria."""
from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import MomentoVistoria
from app.models.vistoria import Vistoria


class VistoriaRepositorio:
    """Consultas e escritas da tabela vistoria."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, vistoria_id: int) -> Vistoria | None:
        return self.db.get(Vistoria, vistoria_id)

    def obter_por_momento(
        self,
        movimentacao_id: int,
        momento: MomentoVistoria,
    ) -> Vistoria | None:
        consulta = select(Vistoria).where(
            Vistoria.movimentacao_id == movimentacao_id,
            Vistoria.momento == momento,
        )
        return self.db.execute(consulta).scalar_one_or_none()

    def listar_por_movimentacao(self, movimentacao_id: int) -> Sequence[Vistoria]:
        consulta = (
            select(Vistoria)
            .where(Vistoria.movimentacao_id == movimentacao_id)
            .order_by(Vistoria.id)
        )
        return self.db.execute(consulta).scalars().all()

    def criar(self, dados: dict) -> Vistoria:
        vistoria = Vistoria(**dados)
        self.db.add(vistoria)
        self.db.flush()
        return vistoria