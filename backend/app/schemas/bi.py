"""Contratos do BI gerencial.

Aqui ficam os contratos do painel: resumo do periodo, serie diaria, consumo e custo por veiculo.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaSaida


class BiPontoSerie(SchemaSaida):
    dia: date
    saidas: int = Field(ge=0)
    retornos: int = Field(ge=0)
    abastecimentos: int = Field(ge=0)
    litros: Decimal = Field(ge=0)
    valor_abastecimento: Decimal = Field(ge=0)
    ordens_abertas: int = Field(ge=0)
    ordens_concluidas: int = Field(ge=0)
    ocorrencias: int = Field(ge=0)


class BiConsumoVeiculo(SchemaSaida):
    veiculo_id: int = Field(gt=0)
    placa: str
    marca: str
    modelo: str
    abastecimentos: int = Field(ge=0)
    litros: Decimal = Field(ge=0)
    valor: Decimal = Field(ge=0)
    km_rodados: int = Field(ge=0)
    km_por_litro: Decimal | None = None
    custo_por_km: Decimal | None = None


class BiCustoVeiculo(SchemaSaida):
    veiculo_id: int = Field(gt=0)
    placa: str
    marca: str
    modelo: str
    abastecimento: Decimal = Field(ge=0)
    manutencao: Decimal = Field(ge=0)
    total: Decimal = Field(ge=0)


class BiHodometroVeiculo(SchemaSaida):
    """Numero atual do hodometro de cada veiculo ativo."""

    veiculo_id: int = Field(gt=0)
    placa: str
    marca: str
    modelo: str
    hodometro_atual: int = Field(ge=0)


class BiResumo(SchemaSaida):
    inicio: date
    fim: date
    dias: int = Field(ge=1)

    movimentacoes_total: int = Field(ge=0)
    movimentacoes_encerradas: int = Field(ge=0)
    movimentacoes_canceladas: int = Field(ge=0)
    movimentacoes_atrasadas: int = Field(ge=0)

    abastecimentos_total: int = Field(ge=0)
    litros_total: Decimal = Field(ge=0)
    valor_abastecimento: Decimal = Field(ge=0)
    preco_medio_litro: Decimal | None = None

    ordens_total: int = Field(ge=0)
    ordens_concluidas: int = Field(ge=0)
    valor_manutencao: Decimal = Field(ge=0)

    ocorrencias_total: int = Field(ge=0)
    ocorrencias_abertas: int = Field(ge=0)

    km_rodados: int = Field(ge=0)
    km_por_litro: Decimal | None = None
    custo_total: Decimal = Field(ge=0)
    custo_por_km: Decimal | None = None


class BiSaida(SchemaSaida):
    gerado_em: datetime
    resumo: BiResumo
    serie: list[BiPontoSerie]
    por_tipo_ocorrencia: dict[str, int]
    por_status_ocorrencia: dict[str, int]
    por_status_ordem: dict[str, int]
    por_status_movimentacao: dict[str, int]
    consumo_por_veiculo: list[BiConsumoVeiculo]
    custo_por_veiculo: list[BiCustoVeiculo]
    hodometro_por_veiculo: list[BiHodometroVeiculo]