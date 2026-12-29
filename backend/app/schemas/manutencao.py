"""Schemas da ordem de manutencao e dos seus itens.

Abertura e exclusiva do gestor, que vem da sessao. O valor_total e somado
dos itens pelo servico, nunca enviado no corpo.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.models.enums import StatusOrdemManutencao, TipoItemManutencao
from app.schemas.base import SchemaEntrada, SchemaSaida


class OrdemManutencaoCriar(SchemaEntrada):
    """Somente gestor. Pode nascer de uma ocorrencia ou de forma avulsa."""

    veiculo_id: int
    ocorrencia_id: int | None = None
    observacao: str | None = Field(default=None, max_length=255)


class OrdemManutencaoAlterarStatus(SchemaEntrada):
    """Transicoes validas sao checadas no servico."""

    status: StatusOrdemManutencao


class OrdemManutencaoSaida(SchemaSaida):
    id: int
    veiculo_id: int
    veiculo_modelo: str | None = None
    ocorrencia_id: int | None
    usuario_gestor_id: int
    status: StatusOrdemManutencao
    aberta_em: datetime
    concluida_em: datetime | None
    valor_total: Decimal
    observacao: str | None
    criado_em: datetime
    atualizado_em: datetime


class ItemManutencaoCriar(SchemaEntrada):
    """A ordem vem da rota. Tipo 'peca' (padrao) ou 'mao_de_obra'."""

    tipo: TipoItemManutencao = TipoItemManutencao.PECA
    descricao: str = Field(min_length=1, max_length=160)
    preco: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class ItemManutencaoSaida(SchemaSaida):
    id: int
    ordem_manutencao_id: int
    tipo: TipoItemManutencao
    descricao: str
    preco: Decimal