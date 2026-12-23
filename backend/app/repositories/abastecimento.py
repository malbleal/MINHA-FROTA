"""Acesso a dados do abastecimento."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.abastecimento import Abastecimento


class AbastecimentoRepositorio:
    """Consultas e escritas da tabela abastecimento."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, abastecimento_id: int) -> Abastecimento | None:
        return self.db.get(Abastecimento, abastecimento_id)

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        veiculo_id: int | None,
        motorista_id: int | None,
        movimentacao_id: int | None,
        inicio: datetime | None,
        fim: datetime | None,
    ) -> Select:
        if veiculo_id is not None:
            consulta = consulta.where(Abastecimento.veiculo_id == veiculo_id)
        if motorista_id is not None:
            consulta = consulta.where(Abastecimento.motorista_id == motorista_id)
        if movimentacao_id is not None:
            consulta = consulta.where(
                Abastecimento.movimentacao_id == movimentacao_id
            )
        if inicio is not None:
            consulta = consulta.where(Abastecimento.abastecido_em >= inicio)
        if fim is not None:
            consulta = consulta.where(Abastecimento.abastecido_em <= fim)
        return consulta

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        movimentacao_id: int | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Abastecimento]:
        consulta = self._aplicar_filtros(
            select(Abastecimento),
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            movimentacao_id=movimentacao_id,
            inicio=inicio,
            fim=fim,
        )
        consulta = (
            consulta.order_by(
                Abastecimento.abastecido_em.desc(),
                Abastecimento.id.desc(),
            )
            .limit(limite)
            .offset(deslocamento)
        )
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        movimentacao_id: int | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Abastecimento.id)),
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            movimentacao_id=movimentacao_id,
            inicio=inicio,
            fim=fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def listar_por_movimentacao(
        self, movimentacao_id: int
    ) -> Sequence[Abastecimento]:
        consulta = (
            select(Abastecimento)
            .where(Abastecimento.movimentacao_id == movimentacao_id)
            .order_by(Abastecimento.id)
        )
        return self.db.execute(consulta).scalars().all()

    def criar(self, dados: dict) -> Abastecimento:
        abastecimento = Abastecimento(**dados)
        self.db.add(abastecimento)
        self.db.flush()
        return abastecimento