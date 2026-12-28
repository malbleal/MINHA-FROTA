"""Schemas do usuario. O codigo de acesso e gerado pelo sistema."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field, model_validator

from app.models.enums import PerfilUsuario
from app.schemas.base import SchemaEntrada, SchemaSaida
from app.schemas.motorista import MotoristaCriar, MotoristaDetalhe


class UsuarioCriar(SchemaEntrada):
    """Cadastro por administrador. Nao recebe codigo_acesso.

    Para o perfil motorista, os dados do motorista sao obrigatorios: usuario e
    motorista nascem na mesma transacao, ja vinculados.
    """

    nome: str = Field(min_length=1, max_length=120)
    perfil: PerfilUsuario
    motorista: MotoristaCriar | None = None

    @model_validator(mode="after")
    def validar_motorista(self) -> "UsuarioCriar":
        if self.perfil is PerfilUsuario.MOTORISTA and self.motorista is None:
            raise ValueError(
                "Para o perfil motorista, informe os dados do motorista "
                "(cpf, cnh_numero, cnh_categoria e cnh_validade)."
            )
        if self.perfil is not PerfilUsuario.MOTORISTA and self.motorista is not None:
            raise ValueError("Dados de motorista so sao aceitos para o perfil motorista.")
        return self


class UsuarioAtualizar(SchemaEntrada):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    perfil: PerfilUsuario | None = None
    ativo: bool | None = None


class UsuarioSaida(SchemaSaida):
    """Saida padrao, sem o codigo de acesso."""

    id: int
    nome: str
    perfil: PerfilUsuario
    ativo: bool
    criado_por_id: int | None
    criado_em: datetime
    atualizado_em: datetime
    motorista: MotoristaDetalhe | None = None


class UsuarioComCodigo(UsuarioSaida):
    """Somente para administrador e gestor (consulta em caso de esquecimento)."""

    codigo_acesso: str = Field(min_length=8, max_length=8)