"""Schemas do usuario. O codigo de acesso e gerado pelo sistema."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.enums import PerfilUsuario
from app.schemas.base import SchemaEntrada, SchemaSaida


class UsuarioCriar(SchemaEntrada):
    """Cadastro por administrador ou gestor. Nao recebe codigo_acesso."""

    nome: str = Field(min_length=1, max_length=120)
    perfil: PerfilUsuario
    unidade_id: int | None = None


class UsuarioAtualizar(SchemaEntrada):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    perfil: PerfilUsuario | None = None
    unidade_id: int | None = None
    ativo: bool | None = None


class UsuarioSaida(SchemaSaida):
    """Saida padrao, sem o codigo de acesso."""

    id: int
    unidade_id: int | None
    nome: str
    perfil: PerfilUsuario
    ativo: bool
    criado_por_id: int | None
    criado_em: datetime
    atualizado_em: datetime


class UsuarioComCodigo(UsuarioSaida):
    """Somente para administrador e gestor (consulta em caso de esquecimento)."""

    codigo_acesso: str = Field(min_length=8, max_length=8)