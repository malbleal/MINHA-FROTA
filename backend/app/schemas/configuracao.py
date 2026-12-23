"""Schemas da configuracao chave/valor do sistema."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import SchemaEntrada, SchemaSaida


class ConfiguracaoAtualizar(SchemaEntrada):
    valor: str = Field(min_length=1, max_length=255)
    descricao: str | None = Field(default=None, max_length=255)


class ConfiguracaoSaida(SchemaSaida):
    id: int
    chave: str
    valor: str
    descricao: str | None
    atualizado_em: datetime