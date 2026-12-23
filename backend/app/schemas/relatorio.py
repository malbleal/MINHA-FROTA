"""Contratos do relatorio de custo e uso.

Nao inclui consumo por tanque cheio: o abastecimento atual nao registra
essa informacao. Calculos e selecao dos registros ficam no servico.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import Field, model_validator

from app.schemas.base import SchemaSaida


class RelatorioValores(SchemaSaida):
    custo_combustivel: Decimal = Field(ge=0)
    custo_manutencao: Decimal = Field(ge=0)
    custo_total: Decimal = Field(ge=0)
    quilometros_rodados: int = Field(ge=0)

    # None representa dados insuficientes quando nao houver km rodados.
    custo_por_km: Decimal | None = Field(ge=0)

    @model_validator(mode="after")
    def validar_ausencia_de_quilometragem(self) -> "RelatorioValores":
        if self.quilometros_rodados == 0 and self.custo_por_km is not None:
            raise ValueError("Sem quilometragem, custo por km deve ser None.")

        if self.quilometros_rodados > 0 and self.custo_por_km is None:
            raise ValueError("Com quilometragem, informe o custo por km.")

        return self


class RelatorioVeiculo(RelatorioValores):
    veiculo_id: int = Field(gt=0)
    placa: str
    marca: str
    modelo: str


class RelatorioSaida(SchemaSaida):
    data_inicio: date
    data_fim: date
    totais: RelatorioValores
    veiculos: list[RelatorioVeiculo]

    @model_validator(mode="after")
    def validar_periodo(self) -> "RelatorioSaida":
        if self.data_fim < self.data_inicio:
            raise ValueError("Data final nao pode ser anterior a data inicial.")
        return self