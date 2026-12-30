"""Schemas da movimentacao e das anotacoes da portaria.

O solicitante e o usuario da portaria vem da sessao, nunca do corpo.
O status muda pelo fluxo (aprovar, iniciar, encerrar, entregar), nao por edicao.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.enums import StatusMovimentacao
from app.schemas.base import SchemaEntrada, SchemaSaida


class MovimentacaoSolicitar(SchemaEntrada):
    """Pedido de veiculo. O solicitante vem da sessao, nunca do corpo."""

    veiculo_id: int
    destinos: list[str] = Field(default_factory=list)


class MovimentacaoIniciar(SchemaEntrada):
    """Solicitante registra o hodometro inicial e comeca a viagem."""

    hodometro_inicial: int = Field(ge=0)


class MovimentacaoEncerrar(SchemaEntrada):
    """Solicitante registra o hodometro final e encerra a viagem."""

    hodometro_retorno: int = Field(ge=0)


class MovimentacaoSaida(SchemaSaida):
    id: int
    veiculo_id: int
    motorista_id: int
    motorista_nome: str | None = None
    veiculo_placa: str | None = None
    veiculo_marca_modelo: str | None = None
    usuario_solicitante_id: int
    usuario_portaria_id: int | None
    status: StatusMovimentacao
    solicitada_em: datetime
    liberada_em: datetime | None
    encerrada_em: datetime | None
    hodometro_saida: int | None
    hodometro_retorno: int | None
    atrasada: bool
    tem_anotacao: bool = False
    destinos: list[str] = Field(default_factory=list)
    criado_em: datetime
    atualizado_em: datetime


class AnotacaoCriar(SchemaEntrada):
    texto: str = Field(min_length=1, max_length=2000)


class AnotacaoSaida(SchemaSaida):
    id: int
    movimentacao_id: int
    usuario_id: int | None
    usuario_nome: str | None = None
    texto: str
    criado_em: datetime