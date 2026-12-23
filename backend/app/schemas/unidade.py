"""Schemas da unidade (Matriz e filiais futuras)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import SchemaEntrada, SchemaSaida


class UnidadeCriar(SchemaEntrada):
    nome: str = Field(min_length=1, max_length=120)


class UnidadeAtualizar(SchemaEntrada):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    ativo: bool | None = None


class UnidadeSaida(SchemaSaida):
    id: int
    nome: str
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime