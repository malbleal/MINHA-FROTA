posto: str = Field(min_length=1, max_length=120)"""Schemas do abastecimento.

Veiculo, motorista e movimentacao vem da movimentacao ativa do usuario.
A foto do comprovante e obrigatoria e e validada no servico (anexo).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaEntrada, SchemaSaida


class AbastecimentoCriar(SchemaEntrada):
    litros: Decimal = Field(gt=0, max_digits=10, decimal_places=3)
    valor_total: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    valor_litro: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=3)
    posto: str | None = Field(default=None, max_length=120)
    hodometro: int = Field(ge=0)
    abastecido_em: datetime


class AbastecimentoSaida(SchemaSaida):
    id: int
    movimentacao_id: int
    veiculo_id: int
    motorista_id: int
    litros: Decimal
    valor_total: Decimal
    valor_litro: Decimal | None
    posto: str | None
    hodometro: int
    abastecido_em: datetime
    usuario_id: int | None
    criado_em: datetime