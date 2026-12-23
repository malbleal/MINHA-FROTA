"""Schemas do motorista. CPF e numero da CNH so aparecem no detalhe."""

from __future__ import annotations

import re
from datetime import date, datetime

from pydantic import Field, computed_field, field_validator

from app.core.security import SituacaoCNH, situacao_cnh
from app.schemas.base import SchemaEntrada, SchemaSaida

CATEGORIAS_CNH = {"A", "B", "C", "D", "E", "AB", "AC", "AD", "AE"}


def _somente_digitos(valor: str) -> str:
    return re.sub(r"\D", "", valor)


def _cpf_valido(cpf: str) -> bool:
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    for posicao in (9, 10):
        soma = sum(int(cpf[n]) * (posicao + 1 - n) for n in range(posicao))
        digito = (soma * 10 % 11) % 10
        if digito != int(cpf[posicao]):
            return False
    return True


def _normalizar_cpf(valor: str) -> str:
    cpf = _somente_digitos(valor)
    if not _cpf_valido(cpf):
        raise ValueError("CPF invalido.")
    return cpf


def _normalizar_categoria(valor: str) -> str:
    categoria = valor.strip().upper()
    if categoria not in CATEGORIAS_CNH:
        raise ValueError("Categoria de CNH invalida.")
    return categoria


class MotoristaCriar(SchemaEntrada):
    unidade_id: int | None = None
    usuario_id: int | None = None
    nome: str = Field(min_length=1, max_length=120)
    cpf: str
    cnh_numero: str = Field(min_length=1, max_length=20)
    cnh_categoria: str = Field(min_length=1, max_length=5)
    cnh_validade: date
    telefone: str | None = Field(default=None, max_length=20)

    @field_validator("cpf")
    @classmethod
    def validar_cpf(cls, valor: str) -> str:
        return _normalizar_cpf(valor)

    @field_validator("cnh_categoria")
    @classmethod
    def validar_categoria(cls, valor: str) -> str:
        return _normalizar_categoria(valor)


class MotoristaAtualizar(SchemaEntrada):
    unidade_id: int | None = None
    usuario_id: int | None = None
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    cpf: str | None = None
    cnh_numero: str | None = Field(default=None, min_length=1, max_length=20)
    cnh_categoria: str | None = Field(default=None, min_length=1, max_length=5)
    cnh_validade: date | None = None
    telefone: str | None = Field(default=None, max_length=20)
    ativo: bool | None = None

    @field_validator("cpf")
    @classmethod
    def validar_cpf(cls, valor: str | None) -> str | None:
        return None if valor is None else _normalizar_cpf(valor)

    @field_validator("cnh_categoria")
    @classmethod
    def validar_categoria(cls, valor: str | None) -> str | None:
        return None if valor is None else _normalizar_categoria(valor)


class MotoristaSaida(SchemaSaida):
    """Saida padrao: sem CPF e sem numero da CNH."""

    id: int
    unidade_id: int | None
    usuario_id: int | None
    nome: str
    cnh_categoria: str
    cnh_validade: date
    telefone: str | None
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime

    @computed_field
    @property
    def cnh_situacao(self) -> SituacaoCNH:
        return situacao_cnh(self.cnh_validade)


class MotoristaDetalhe(MotoristaSaida):
    """Somente para administrador e gestor."""

    cpf: str
    cnh_numero: str