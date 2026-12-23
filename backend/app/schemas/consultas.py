"""Filtros de consulta da API do Minha Frota.

Os campos definidos aqui sao parametros da API, nao novas colunas.
O servico deve aplicar autorizacao antes de consultar os registros.
"""

from __future__ import annotations

from datetime import date

from pydantic import Field, model_validator

from app.models.enums import (
    StatusMovimentacao,
    StatusOcorrencia,
    StatusOrdemManutencao,
    StatusVeiculo,
)
from app.schemas.base import SchemaEntrada


class FiltroPeriodo(SchemaEntrada):
    data_inicio: date | None = None
    data_fim: date | None = None

    @model_validator(mode="after")
    def validar_periodo(self) -> "FiltroPeriodo":
        if (
            self.data_inicio is not None
            and self.data_fim is not None
            and self.data_fim < self.data_inicio
        ):
            raise ValueError("Data final nao pode ser anterior a data inicial.")
        return self


class VeiculoFiltros(SchemaEntrada):
    """Busca por placa ou modelo; identificador interno ainda nao existe."""

    busca: str | None = Field(default=None, min_length=1, max_length=120)
    status: StatusVeiculo | None = None
    mostrar_inativos: bool = False


class MotoristaFiltros(SchemaEntrada):
    """Busca por nome; matricula ainda nao existe no modelo."""

    busca: str | None = Field(default=None, min_length=1, max_length=120)
    mostrar_inativos: bool = False


class MovimentacaoFiltros(FiltroPeriodo):
    veiculo_id: int | None = Field(default=None, gt=0)
    motorista_id: int | None = Field(default=None, gt=0)
    status: StatusMovimentacao | None = None


class AbastecimentoFiltros(FiltroPeriodo):
    veiculo_id: int | None = Field(default=None, gt=0)


class ManutencaoFiltros(SchemaEntrada):
    status: StatusOrdemManutencao | None = None


class OcorrenciaFiltros(SchemaEntrada):
    status: StatusOcorrencia | None = None


class DocumentoFiltros(SchemaEntrada):
    veiculo_id: int | None = Field(default=None, gt=0)
    somente_vencidos_ou_a_vencer: bool = False


class RelatorioFiltros(FiltroPeriodo):
    """O servico resolve a data final vazia como hoje no fuso da aplicacao."""

    veiculo_id: int | None = Field(default=None, gt=0)