"""Schemas do veiculo. O status segue o fluxo da movimentacao, nao a edicao."""

from __future__ import annotations

import re
from datetime import date, datetime

from pydantic import Field, field_validator

from app.models.enums import StatusVeiculo
from app.schemas.base import SchemaEntrada, SchemaSaida

PADRAO_PLACA = re.compile(r"^[A-Z]{3}\d[A-Z0-9]\d{2}$")
ANO_MINIMO = 1900


def _normalizar_placa(valor: str) -> str:
    placa = re.sub(r"[\s-]", "", valor).upper()
    if not PADRAO_PLACA.fullmatch(placa):
        raise ValueError("Placa invalida (use ABC1234 ou ABC1D23).")
    return placa


def _normalizar_renavam(valor: str) -> str:
    renavam = re.sub(r"\D", "", valor)
    if not 9 <= len(renavam) <= 11:
        raise ValueError("Renavam deve ter de 9 a 11 digitos.")
    return renavam


def _validar_ano(valor: int | None) -> int | None:
    if valor is None:
        return None
    limite = date.today().year + 1
    if not ANO_MINIMO <= valor <= limite:
        raise ValueError(f"Ano deve estar entre {ANO_MINIMO} e {limite}.")
    return valor


class VeiculoCriar(SchemaEntrada):
    placa: str
    renavam: str | None = None
    marca: str = Field(min_length=1, max_length=60)
    modelo: str = Field(min_length=1, max_length=80)
    ano_fabricacao: int | None = None
    ano_modelo: int | None = None
    cor: str | None = Field(default=None, max_length=40)
    tipo: str | None = Field(default=None, max_length=40)
    hodometro_atual: int = Field(default=0, ge=0)

    @field_validator("placa")
    @classmethod
    def validar_placa(cls, valor: str) -> str:
        return _normalizar_placa(valor)

    @field_validator("renavam")
    @classmethod
    def validar_renavam(cls, valor: str | None) -> str | None:
        return None if valor is None else _normalizar_renavam(valor)

    @field_validator("ano_fabricacao", "ano_modelo")
    @classmethod
    def validar_anos(cls, valor: int | None) -> int | None:
        return _validar_ano(valor)


class VeiculoAtualizar(SchemaEntrada):
    placa: str | None = None
    renavam: str | None = None
    marca: str | None = Field(default=None, min_length=1, max_length=60)
    modelo: str | None = Field(default=None, min_length=1, max_length=80)
    ano_fabricacao: int | None = None
    ano_modelo: int | None = None
    cor: str | None = Field(default=None, max_length=40)
    tipo: str | None = Field(default=None, max_length=40)
    hodometro_atual: int | None = Field(default=None, ge=0)
    ativo: bool | None = None

    @field_validator("placa")
    @classmethod
    def validar_placa(cls, valor: str | None) -> str | None:
        return None if valor is None else _normalizar_placa(valor)

    @field_validator("renavam")
    @classmethod
    def validar_renavam(cls, valor: str | None) -> str | None:
        return None if valor is None else _normalizar_renavam(valor)

    @field_validator("ano_fabricacao", "ano_modelo")
    @classmethod
    def validar_anos(cls, valor: int | None) -> int | None:
        return _validar_ano(valor)


class VeiculoSaida(SchemaSaida):
    id: int
    placa: str
    renavam: str | None
    marca: str
    modelo: str
    ano_fabricacao: int | None
    ano_modelo: int | None
    cor: str | None
    tipo: str | None
    hodometro_atual: int
    status: StatusVeiculo
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime


class HodometroLeitura(SchemaSaida):
    """Uma leitura do hodometro, de onde ela veio e a que registro se refere."""

    momento: datetime
    origem: str
    valor: int
    referencia_id: int | None = None


class HodometroHistorico(SchemaSaida):
    veiculo_id: int
    placa: str
    modelo: str
    hodometro_atual: int
    leituras: list[HodometroLeitura]