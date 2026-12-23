"""Dependencias compartilhadas pelas rotas da API."""
from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NaoAutenticado, SemPermissao
from app.db.session import get_db
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario

Sessao = Annotated[Session, Depends(get_db)]
CodigoAcesso = Annotated[str | None, Header(alias="X-Codigo-Acesso")]


def usuario_atual(db: Sessao, codigo: CodigoAcesso = None) -> Usuario:
    """Identifica o usuario pelo codigo de acesso enviado no cabecalho."""
    if not codigo:
        raise NaoAutenticado(
            "Informe o codigo de acesso no cabecalho X-Codigo-Acesso."
        )
    consulta = select(Usuario).where(Usuario.codigo_acesso == codigo)
    usuario = db.execute(consulta).scalar_one_or_none()
    if usuario is None:
        raise NaoAutenticado("Codigo de acesso nao reconhecido.")
    if not usuario.ativo:
        raise NaoAutenticado("Usuario inativo.")
    return usuario


UsuarioAtual = Annotated[Usuario, Depends(usuario_atual)]


def exigir_perfis(*perfis: PerfilUsuario) -> Callable[[Usuario], Usuario]:
    """Monta a dependencia que libera apenas os perfis informados.

    O administrador e master e passa em qualquer verificacao.
    """
    permitidos = frozenset(perfis)

    def dependencia(usuario: UsuarioAtual) -> Usuario:
        if usuario.perfil is PerfilUsuario.ADMINISTRADOR:
            return usuario
        if usuario.perfil not in permitidos:
            raise SemPermissao(
                f"Perfil {usuario.perfil.value} nao tem acesso a esta operacao."
            )
        return usuario

    return dependencia