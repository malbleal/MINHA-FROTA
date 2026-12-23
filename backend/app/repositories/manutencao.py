"""Acesso a dados da ordem de manutencao e dos seus itens."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.enums import StatusOrdemManutencao
from app.models.item_manutencao import ItemManutencao
from app.models.movimentacao import Movimentacao
from app.models.ordem_manutencao import OrdemManutencao
from app.repositories.movimentacao import STATUS_ABERTOS

STATUS_ORDEM_ABERTOS = (
    StatusOrdemManutencao.ABERTA,
    StatusOrdemManutencao.EM_ANDAMENTO,
)

CENTAVO = Decimal("0.01")


class OrdemManutencaoRepositorio:
    """Consultas e escritas da tabela ordem_manutencao."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, ordem_id: int) -> OrdemManutencao | None:
        return self.db.get(OrdemManutencao, ordem_id)

    def obter_para_atualizacao(self, ordem_id: int) -> OrdemManutencao | None:
        """Trava a linha da ordem ate o fim da transacao."""
        consulta = (
            select(OrdemManutencao)
            .where(OrdemManutencao.id == ordem_id)
            .with_for_update()
        )
        return self.db.execute(consulta).scalar_one_or_none()

    def existe_ordem_aberta(self, veiculo_id: int) -> bool:
        consulta = select(func.count(OrdemManutencao.id)).where(
            OrdemManutencao.veiculo_id == veiculo_id,
            OrdemManutencao.status.in_(STATUS_ORDEM_ABERTOS),
        )
        return int(self.db.execute(consulta).scalar_one()) > 0

    def existe_movimentacao_aberta(self, veiculo_id: int) -> bool:
        consulta = select(func.count(Movimentacao.id)).where(
            Movimentacao.veiculo_id == veiculo_id,
            Movimentacao.status.in_(STATUS_ABERTOS),
        )
        return int(self.db.execute(consulta).scalar_one()) > 0

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        veiculo_id: int | None,
        ocorrencia_id: int | None,
        status: StatusOrdemManutencao | None,
        inicio: datetime | None,
        fim: datetime | None,
    ) -> Select:
        if veiculo_id is not None:
            consulta = consulta.where(OrdemManutencao.veiculo_id == veiculo_id)
        if ocorrencia_id is not None:
            consulta = consulta.where(OrdemManutencao.ocorrencia_id == ocorrencia_id)
        if status is not None:
            consulta = consulta.where(OrdemManutencao.status == status)
        if inicio is not None:
            consulta = consulta.where(OrdemManutencao.aberta_em >= inicio)
        if fim is not None:
            consulta = consulta.where(OrdemManutencao.aberta_em <= fim)
        return consulta

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        ocorrencia_id: int | None = None,
        status: StatusOrdemManutencao | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[OrdemManutencao]:
        consulta = self._aplicar_filtros(
            select(OrdemManutencao),
            veiculo_id=veiculo_id,
            ocorrencia_id=ocorrencia_id,
            status=status,
            inicio=inicio,
            fim=fim,
        )
        consulta = (
            consulta.order_by(
                OrdemManutencao.aberta_em.desc(),
                OrdemManutencao.id.desc(),
            )
            .limit(limite)
            .offset(deslocamento)
        )
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        veiculo_id: int | None = None,
        ocorrencia_id: int | None = None,
        status: StatusOrdemManutencao | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(OrdemManutencao.id)),
            veiculo_id=veiculo_id,
            ocorrencia_id=ocorrencia_id,
            status=status,
            inicio=inicio,
            fim=fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def criar(self, dados: dict) -> OrdemManutencao:
        ordem = OrdemManutencao(**dados)
        self.db.add(ordem)
        self.db.flush()
        return ordem

    def atualizar(self, ordem: OrdemManutencao, dados: dict) -> OrdemManutencao:
        for campo, valor in dados.items():
            setattr(ordem, campo, valor)
        self.db.flush()
        return ordem


class ItemManutencaoRepositorio:
    """Consultas e escritas da tabela item_manutencao."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, item_id: int) -> ItemManutencao | None:
        return self.db.get(ItemManutencao, item_id)

    def listar_por_ordem(self, ordem_id: int) -> Sequence[ItemManutencao]:
        consulta = (
            select(ItemManutencao)
            .where(ItemManutencao.ordem_manutencao_id == ordem_id)
            .order_by(ItemManutencao.id)
        )
        return self.db.execute(consulta).scalars().all()

    def somar_preco(self, ordem_id: int) -> Decimal:
        consulta = select(
            func.coalesce(func.sum(ItemManutencao.preco), 0)
        ).where(ItemManutencao.ordem_manutencao_id == ordem_id)
        total = self.db.execute(consulta).scalar_one()
        return Decimal(total).quantize(CENTAVO)

    def criar(self, dados: dict) -> ItemManutencao:
        item = ItemManutencao(**dados)
        self.db.add(item)
        self.db.flush()
        return item

    def remover(self, item: ItemManutencao) -> None:
        self.db.delete(item)
        self.db.flush()