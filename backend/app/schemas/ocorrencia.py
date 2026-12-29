"""Schemas da ocorrencia. O vinculo tardio a movimentacao e da portaria."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.enums import StatusOcorrencia, TipoOcorrencia
from app.schemas.base import SchemaEntrada, SchemaSaida


class OcorrenciaCriar(SchemaEntrada):
    """Motorista registra. Se nao houver movimentacao, a portaria vincula depois."""

    veiculo_id: int
    movimentacao_id: int | None = None
    tipo: TipoOcorrencia
    descricao: str = Field(min_length=1, max_length=4000)


class OcorrenciaVincular(SchemaEntrada):
    """Somente portaria."""

    movimentacao_id: int


class OcorrenciaAlterarStatus(SchemaEntrada):
    status: StatusOcorrencia


class OcorrenciaSaida(SchemaSaida):
    id: int
    veiculo_id: int
    veiculo_placa: str | None = None
    veiculo_marca_modelo: str | None = None
    movimentacao_id: int | None
    motorista_id: int
    tipo: TipoOcorrencia
    descricao: str
    status: StatusOcorrencia
    registrada_em: datetime
    usuario_vinculo_id: int | None
    vinculada_em: datetime | None
    criado_em: datetime
    atualizado_em: datetime