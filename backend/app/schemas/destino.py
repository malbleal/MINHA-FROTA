"""Contratos do catalogo de destinos."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import SchemaEntrada, SchemaSaida


class DestinoCriar(SchemaEntrada):
    nome: str = Field(min_length=1, max_length=120)


class DestinoAtualizar(SchemaEntrada):
    nome: str = Field(min_length=1, max_length=120)


class DestinoSaida(SchemaSaida):
    id: int
    nome: str
    criado_em: datetime