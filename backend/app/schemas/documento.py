"""Schemas do documento do veiculo (CRLV, seguro, IPVA, licenciamento)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import Field, model_validator

from app.models.enums import TipoDocumento
from app.schemas.base import SchemaEntrada, SchemaSaida


def _validar_datas(emissao: date | None, validade: date | None) -> None:
    if emissao is not None and validade is not None and validade < emissao:
        raise ValueError("Validade nao pode ser anterior a emissao.")


class DocumentoCriar(SchemaEntrada):
    veiculo_id: int
    tipo: TipoDocumento
    numero: str | None = Field(default=None, max_length=60)
    emissao: date | None = None
    validade: date | None = None

    @model_validator(mode="after")
    def validar_periodo(self) -> "DocumentoCriar":
        _validar_datas(self.emissao, self.validade)
        return self


class DocumentoAtualizar(SchemaEntrada):
    tipo: TipoDocumento | None = None
    numero: str | None = Field(default=None, max_length=60)
    emissao: date | None = None
    validade: date | None = None
    ativo: bool | None = None

    @model_validator(mode="after")
    def validar_periodo(self) -> "DocumentoAtualizar":
        _validar_datas(self.emissao, self.validade)
        return self


class DocumentoSaida(SchemaSaida):
    id: int
    veiculo_id: int
    tipo: TipoDocumento
    numero: str | None
    emissao: date | None
    validade: date | None
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime