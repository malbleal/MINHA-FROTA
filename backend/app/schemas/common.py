"""Schemas de uso geral: mensagens e paginacao."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import Field

from app.schemas.base import SchemaSaida

T = TypeVar("T")


class Mensagem(SchemaSaida):
    """Resposta simples com uma mensagem."""

    detalhe: str


class Paginacao(SchemaSaida):
    """Metadados de paginacao."""

    total: int = Field(ge=0)
    pagina: int = Field(ge=1)
    tamanho: int = Field(ge=1)


class Pagina(SchemaSaida, Generic[T]):
    """Lista paginada de qualquer schema de saida."""

    itens: list[T]
    total: int = Field(ge=0)
    pagina: int = Field(ge=1)
    tamanho: int = Field(ge=1)