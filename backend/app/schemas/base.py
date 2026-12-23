"""Configuracao comum dos schemas Pydantic do Minha Frota."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SchemaBase(BaseModel):
    """Base de todos os schemas do projeto."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )


class SchemaEntrada(SchemaBase):
    """Base dos schemas de entrada: rejeita campos desconhecidos."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        extra="forbid",
    )


class SchemaSaida(SchemaBase):
    """Base dos schemas de saida: le os atributos dos modelos SQLAlchemy."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )