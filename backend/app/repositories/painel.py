"""Consultas agregadas do painel. Somente leitura: nao faz flush nem commit."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.abastecimento import Abastecimento
from app.models.documento import Documento
from app.models.enums import (
    StatusMovimentacao,
    StatusOcorrencia,
    StatusOrdemManutencao,
    StatusVeiculo,
)
from app.models.motorista import Motorista
from app.models.movimentacao import Movimentacao
from app.models.ocorrencia import Ocorrencia
from app.models.ordem_manutencao import OrdemManutencao
from app.models.veiculo import Veiculo


def _chave(valor: object) -> str:
    """Normaliza o valor do enum gravado como VARCHAR."""
    return str(getattr(valor, "value", valor))


class PainelRepositorio:
    """Agregacoes usadas pelos indicadores do painel."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _contar_por_status(self, modelo, coluna, *filtros) -> dict[str, int]:
        consulta = select(coluna, func.count(modelo.id))
        if filtros:
            consulta = consulta.where(*filtros)
        consulta = consulta.group_by(coluna)
        return {
            _chave(chave): int(total)
            for chave, total in self.db.execute(consulta)
        }

    def totais_veiculos(self) -> dict[str, int]:
        return self._contar_por_status(Veiculo, Veiculo.status, Veiculo.ativo.is_(True))

    def totais_movimentacoes(self) -> dict[str, int]:
        return self._contar_por_status(Movimentacao, Movimentacao.status)

    def totais_ordens(self) -> dict[str, int]:
        return self._contar_por_status(OrdemManutencao, OrdemManutencao.status)

    def totais_ocorrencias(self) -> dict[str, int]:
        return self._contar_por_status(Ocorrencia, Ocorrencia.status)

    def contar_veiculos_ativos(self) -> int:
        consulta = select(func.count(Veiculo.id)).where(Veiculo.ativo.is_(True))
        return int(self.db.execute(consulta).scalar_one())

    def contar_veiculos_por_status(self, status: StatusVeiculo) -> int:
        consulta = select(func.count(Veiculo.id)).where(
            Veiculo.ativo.is_(True),
            Veiculo.status == status,
        )
        return int(self.db.execute(consulta).scalar_one())

    def contar_saidas(self, inicio: datetime, fim: datetime) -> int:
        consulta = select(func.count(Movimentacao.id)).where(
            Movimentacao.liberada_em.is_not(None),
            Movimentacao.liberada_em >= inicio,
            Movimentacao.liberada_em < fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def contar_retornos(self, inicio: datetime, fim: datetime) -> int:
        consulta = select(func.count(Movimentacao.id)).where(
            Movimentacao.encerrada_em.is_not(None),
            Movimentacao.encerrada_em >= inicio,
            Movimentacao.encerrada_em < fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def contar_retornos_atrasados(self) -> int:
        consulta = select(func.count(Movimentacao.id)).where(
            Movimentacao.atrasada.is_(True),
            Movimentacao.status == StatusMovimentacao.EM_USO,
        )
        return int(self.db.execute(consulta).scalar_one())

    def somar_combustivel(self, inicio: datetime, fim: datetime) -> Decimal:
        consulta = select(
            func.coalesce(func.sum(Abastecimento.valor_total), 0)
        ).where(
            Abastecimento.abastecido_em >= inicio,
            Abastecimento.abastecido_em < fim,
        )
        return Decimal(self.db.execute(consulta).scalar_one())

    def somar_manutencao_concluida(self, inicio: datetime, fim: datetime) -> Decimal:
        consulta = select(
            func.coalesce(func.sum(OrdemManutencao.valor_total), 0)
        ).where(
            OrdemManutencao.status == StatusOrdemManutencao.CONCLUIDA,
            OrdemManutencao.concluida_em.is_not(None),
            OrdemManutencao.concluida_em >= inicio,
            OrdemManutencao.concluida_em < fim,
        )
        return Decimal(self.db.execute(consulta).scalar_one())

    def contar_ordens_em_andamento(self) -> int:
        consulta = select(func.count(OrdemManutencao.id)).where(
            OrdemManutencao.status == StatusOrdemManutencao.EM_ANDAMENTO
        )
        return int(self.db.execute(consulta).scalar_one())

    def contar_ocorrencias_em_aberto(self) -> int:
        """Conta o que ainda nao foi resolvido nem cancelado."""
        consulta = select(func.count(Ocorrencia.id)).where(
            Ocorrencia.status.in_(
                (StatusOcorrencia.ABERTA, StatusOcorrencia.EM_ANALISE)
            )
        )
        return int(self.db.execute(consulta).scalar_one())

    def motoristas_cnh_a_vencer(self, limite: date) -> Sequence[Motorista]:
        consulta = (
            select(Motorista)
            .where(
                Motorista.ativo.is_(True),
                Motorista.cnh_validade <= limite,
            )
            .order_by(Motorista.cnh_validade)
        )
        return self.db.execute(consulta).scalars().all()

    def documentos_a_vencer(self, limite: date) -> Sequence[Documento]:
        consulta = (
            select(Documento)
            .where(
                Documento.ativo.is_(True),
                Documento.validade.is_not(None),
                Documento.validade <= limite,
            )
            .order_by(Documento.validade)
        )
        return self.db.execute(consulta).scalars().all()

    def movimentacoes_recentes(self, limite: int = 10) -> Sequence[Movimentacao]:
        consulta = (
            select(Movimentacao)
            .order_by(
                Movimentacao.solicitada_em.desc(),
                Movimentacao.id.desc(),
            )
            .limit(limite)
        )
        return self.db.execute(consulta).scalars().all()