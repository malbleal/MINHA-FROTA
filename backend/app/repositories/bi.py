"""Consultas agregadas do BI. Somente leitura: nao faz flush nem commit."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.abastecimento import Abastecimento
from app.models.enums import StatusOrdemManutencao
from app.models.movimentacao import Movimentacao
from app.models.ocorrencia import Ocorrencia
from app.models.ordem_manutencao import OrdemManutencao
from app.models.veiculo import Veiculo


def _chave(valor: object) -> str:
    """Normaliza o valor do enum gravado como VARCHAR."""
    return str(getattr(valor, "value", valor))


class BiRepositorio:
    """Agregacoes por periodo usadas pelo BI."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # -- movimentacoes -------------------------------------------------
    def movimentacoes_por_status(
        self, inicio: datetime, fim: datetime
    ) -> dict[str, int]:
        consulta = (
            select(Movimentacao.status, func.count(Movimentacao.id))
            .where(
                Movimentacao.solicitada_em >= inicio,
                Movimentacao.solicitada_em < fim,
            )
            .group_by(Movimentacao.status)
        )
        return {_chave(k): int(v) for k, v in self.db.execute(consulta)}

    def movimentacoes_atrasadas(self, inicio: datetime, fim: datetime) -> int:
        consulta = select(func.count(Movimentacao.id)).where(
            Movimentacao.atrasada.is_(True),
            Movimentacao.solicitada_em >= inicio,
            Movimentacao.solicitada_em < fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def km_rodados(self, inicio: datetime, fim: datetime) -> int:
        consulta = select(
            func.coalesce(
                func.sum(
                    Movimentacao.hodometro_retorno - Movimentacao.hodometro_saida
                ),
                0,
            )
        ).where(
            Movimentacao.encerrada_em.is_not(None),
            Movimentacao.encerrada_em >= inicio,
            Movimentacao.encerrada_em < fim,
            Movimentacao.hodometro_saida.is_not(None),
            Movimentacao.hodometro_retorno.is_not(None),
        )
        return int(self.db.execute(consulta).scalar_one())

    def km_por_veiculo(self, inicio: datetime, fim: datetime) -> dict[int, int]:
        consulta = (
            select(
                Movimentacao.veiculo_id,
                func.coalesce(
                    func.sum(
                        Movimentacao.hodometro_retorno
                        - Movimentacao.hodometro_saida
                    ),
                    0,
                ),
            )
            .where(
                Movimentacao.encerrada_em.is_not(None),
                Movimentacao.encerrada_em >= inicio,
                Movimentacao.encerrada_em < fim,
                Movimentacao.hodometro_saida.is_not(None),
                Movimentacao.hodometro_retorno.is_not(None),
            )
            .group_by(Movimentacao.veiculo_id)
        )
        return {int(k): int(v) for k, v in self.db.execute(consulta)}

    # -- abastecimento -------------------------------------------------
    def abastecimentos_totais(
        self, inicio: datetime, fim: datetime
    ) -> tuple[int, Decimal, Decimal]:
        consulta = select(
            func.count(Abastecimento.id),
            func.coalesce(func.sum(Abastecimento.litros), 0),
            func.coalesce(func.sum(Abastecimento.valor_total), 0),
        ).where(
            Abastecimento.abastecido_em >= inicio,
            Abastecimento.abastecido_em < fim,
        )
        total, litros, valor = self.db.execute(consulta).one()
        return int(total), Decimal(litros), Decimal(valor)

    def custo_abastecimento_por_veiculo(
        self, inicio: datetime, fim: datetime
    ) -> dict[int, Decimal]:
        consulta = (
            select(
                Abastecimento.veiculo_id,
                func.coalesce(func.sum(Abastecimento.valor_total), 0),
            )
            .where(
                Abastecimento.abastecido_em >= inicio,
                Abastecimento.abastecido_em < fim,
            )
            .group_by(Abastecimento.veiculo_id)
        )
        return {int(k): Decimal(v) for k, v in self.db.execute(consulta)}

    def consumo_por_veiculo(
        self, inicio: datetime, fim: datetime, limite: int = 10
    ) -> list[tuple[int, str, str, int, Decimal, Decimal]]:
        consulta = (
            select(
                Veiculo.id,
                Veiculo.placa,
                Veiculo.modelo,
                func.count(Abastecimento.id),
                func.coalesce(func.sum(Abastecimento.litros), 0),
                func.coalesce(func.sum(Abastecimento.valor_total), 0),
            )
            .join(Abastecimento, Abastecimento.veiculo_id == Veiculo.id)
            .where(
                Abastecimento.abastecido_em >= inicio,
                Abastecimento.abastecido_em < fim,
            )
            .group_by(Veiculo.id, Veiculo.placa, Veiculo.modelo)
            .order_by(func.coalesce(func.sum(Abastecimento.valor_total), 0).desc())
            .limit(limite)
        )
        return [
            (int(i), str(p), str(m), int(c), Decimal(l), Decimal(v))
            for i, p, m, c, l, v in self.db.execute(consulta)
        ]

    # -- manutencao ----------------------------------------------------
    def ordens_por_status(self, inicio: datetime, fim: datetime) -> dict[str, int]:
        consulta = (
            select(OrdemManutencao.status, func.count(OrdemManutencao.id))
            .where(
                OrdemManutencao.aberta_em >= inicio,
                OrdemManutencao.aberta_em < fim,
            )
            .group_by(OrdemManutencao.status)
        )
        return {_chave(k): int(v) for k, v in self.db.execute(consulta)}

    def ordens_concluidas_valor(self, inicio: datetime, fim: datetime) -> Decimal:
        consulta = select(
            func.coalesce(func.sum(OrdemManutencao.valor_total), 0)
        ).where(
            OrdemManutencao.status == StatusOrdemManutencao.CONCLUIDA,
            OrdemManutencao.concluida_em.is_not(None),
            OrdemManutencao.concluida_em >= inicio,
            OrdemManutencao.concluida_em < fim,
        )
        return Decimal(self.db.execute(consulta).scalar_one())

    def custo_manutencao_por_veiculo(
        self, inicio: datetime, fim: datetime
    ) -> dict[int, Decimal]:
        consulta = (
            select(
                OrdemManutencao.veiculo_id,
                func.coalesce(func.sum(OrdemManutencao.valor_total), 0),
            )
            .where(
                OrdemManutencao.status == StatusOrdemManutencao.CONCLUIDA,
                OrdemManutencao.concluida_em.is_not(None),
                OrdemManutencao.concluida_em >= inicio,
                OrdemManutencao.concluida_em < fim,
            )
            .group_by(OrdemManutencao.veiculo_id)
        )
        return {int(k): Decimal(v) for k, v in self.db.execute(consulta)}

    # -- ocorrencia ----------------------------------------------------
    def ocorrencias_por_tipo(self, inicio: datetime, fim: datetime) -> dict[str, int]:
        consulta = (
            select(Ocorrencia.tipo, func.count(Ocorrencia.id))
            .where(
                Ocorrencia.registrada_em >= inicio,
                Ocorrencia.registrada_em < fim,
            )
            .group_by(Ocorrencia.tipo)
        )
        return {_chave(k): int(v) for k, v in self.db.execute(consulta)}

    def ocorrencias_por_status(
        self, inicio: datetime, fim: datetime
    ) -> dict[str, int]:
        consulta = (
            select(Ocorrencia.status, func.count(Ocorrencia.id))
            .where(
                Ocorrencia.registrada_em >= inicio,
                Ocorrencia.registrada_em < fim,
            )
            .group_by(Ocorrencia.status)
        )
        return {_chave(k): int(v) for k, v in self.db.execute(consulta)}

    # -- serie diaria --------------------------------------------------
    def serie_saidas(self, inicio: datetime, fim: datetime) -> dict[date, int]:
        dia = func.date(Movimentacao.liberada_em)
        consulta = (
            select(dia, func.count(Movimentacao.id))
            .where(
                Movimentacao.liberada_em.is_not(None),
                Movimentacao.liberada_em >= inicio,
                Movimentacao.liberada_em < fim,
            )
            .group_by(dia)
        )
        return {d: int(v) for d, v in self.db.execute(consulta)}

    def serie_retornos(self, inicio: datetime, fim: datetime) -> dict[date, int]:
        dia = func.date(Movimentacao.encerrada_em)
        consulta = (
            select(dia, func.count(Movimentacao.id))
            .where(
                Movimentacao.encerrada_em.is_not(None),
                Movimentacao.encerrada_em >= inicio,
                Movimentacao.encerrada_em < fim,
            )
            .group_by(dia)
        )
        return {d: int(v) for d, v in self.db.execute(consulta)}

    def serie_abastecimentos(
        self, inicio: datetime, fim: datetime
    ) -> dict[date, tuple[int, Decimal, Decimal]]:
        dia = func.date(Abastecimento.abastecido_em)
        consulta = (
            select(
                dia,
                func.count(Abastecimento.id),
                func.coalesce(func.sum(Abastecimento.litros), 0),
                func.coalesce(func.sum(Abastecimento.valor_total), 0),
            )
            .where(
                Abastecimento.abastecido_em >= inicio,
                Abastecimento.abastecido_em < fim,
            )
            .group_by(dia)
        )
        return {
            d: (int(c), Decimal(l), Decimal(v))
            for d, c, l, v in self.db.execute(consulta)
        }

    def serie_ordens_abertas(self, inicio: datetime, fim: datetime) -> dict[date, int]:
        dia = func.date(OrdemManutencao.aberta_em)
        consulta = (
            select(dia, func.count(OrdemManutencao.id))
            .where(
                OrdemManutencao.aberta_em >= inicio,
                OrdemManutencao.aberta_em < fim,
            )
            .group_by(dia)
        )
        return {d: int(v) for d, v in self.db.execute(consulta)}

    def serie_ordens_concluidas(
        self, inicio: datetime, fim: datetime
    ) -> dict[date, int]:
        dia = func.date(OrdemManutencao.concluida_em)
        consulta = (
            select(dia, func.count(OrdemManutencao.id))
            .where(
                OrdemManutencao.concluida_em.is_not(None),
                OrdemManutencao.concluida_em >= inicio,
                OrdemManutencao.concluida_em < fim,
            )
            .group_by(dia)
        )
        return {d: int(v) for d, v in self.db.execute(consulta)}

    def serie_ocorrencias(self, inicio: datetime, fim: datetime) -> dict[date, int]:
        dia = func.date(Ocorrencia.registrada_em)
        consulta = (
            select(dia, func.count(Ocorrencia.id))
            .where(
                Ocorrencia.registrada_em >= inicio,
                Ocorrencia.registrada_em < fim,
            )
            .group_by(dia)
        )
        return {d: int(v) for d, v in self.db.execute(consulta)}

    # -- apoio ---------------------------------------------------------
    def veiculos_por_ids(self, ids: list[int]) -> dict[int, tuple[str, str]]:
        if not ids:
            return {}
        consulta = select(Veiculo.id, Veiculo.placa, Veiculo.modelo).where(
            Veiculo.id.in_(ids)
        )
        return {int(i): (str(p), str(m)) for i, p, m in self.db.execute(consulta)}

    def hodometro_por_veiculo(self) -> list[tuple[int, str, str, int]]:
        """Numero atual do hodometro de cada veiculo ativo, por placa."""
        consulta = (
            select(Veiculo.id, Veiculo.placa, Veiculo.modelo, Veiculo.hodometro_atual)
            .where(Veiculo.ativo.is_(True))
            .order_by(Veiculo.placa)
        )
        return [
            (int(i), str(p), str(m), int(h))
            for i, p, m, h in self.db.execute(consulta)
        ]