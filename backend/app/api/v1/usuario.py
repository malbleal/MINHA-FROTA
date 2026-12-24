"""Rotas de usuario. Cadastro e leitura restritos a administrador e gestor."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, exigir_perfis
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.common import Pagina
from app.schemas.usuario import UsuarioAtualizar, UsuarioComCodigo, UsuarioCriar
from app.services.usuario import UsuarioServico

router = APIRouter(prefix="/usuarios", tags=["usuario"])

Cadastro = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.GESTOR))]


@router.post(
    "",
    response_model=UsuarioComCodigo,
    status_code=status.HTTP_201_CREATED,
)
def criar_usuario(
    dados: UsuarioCriar,
    db: Sessao,
    gestor: Cadastro,
) -> UsuarioComCodigo:
    """Cadastra o usuario e devolve o codigo de acesso gerado."""
    usuario = UsuarioServico(db).criar(dados, gestor)
    return UsuarioComCodigo.model_validate(usuario)


@router.get("", response_model=Pagina[UsuarioComCodigo])
def listar_usuarios(
    db: Sessao,
    gestor: Cadastro,
    perfil: PerfilUsuario | None = None,
    ativo: bool | None = None,
    unidade_id: int | None = None,
    nome: str | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[UsuarioComCodigo]:
    """Lista os usuarios com filtros e paginacao."""
    itens, total = UsuarioServico(db).listar(
        perfil=perfil,
        ativo=ativo,
        unidade_id=unidade_id,
        nome=nome,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    return Pagina[UsuarioComCodigo](
        itens=[UsuarioComCodigo.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{usuario_id}", response_model=UsuarioComCodigo)
def obter_usuario(
    usuario_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> UsuarioComCodigo:
    """Devolve o usuario com o codigo de acesso."""
    usuario = UsuarioServico(db).obter(usuario_id)
    return UsuarioComCodigo.model_validate(usuario)


@router.patch("/{usuario_id}", response_model=UsuarioComCodigo)
def atualizar_usuario(
    usuario_id: int,
    dados: UsuarioAtualizar,
    db: Sessao,
    gestor: Cadastro,
) -> UsuarioComCodigo:
    """Altera apenas os campos enviados."""
    usuario = UsuarioServico(db).atualizar(usuario_id, dados)
    return UsuarioComCodigo.model_validate(usuario)


@router.delete("/{usuario_id}", response_model=UsuarioComCodigo)
def inativar_usuario(
    usuario_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> UsuarioComCodigo:
    """Inativa o usuario sem apagar o registro."""
    usuario = UsuarioServico(db).inativar(usuario_id, gestor)
    return UsuarioComCodigo.model_validate(usuario)


@router.post("/{usuario_id}/reativar", response_model=UsuarioComCodigo)
def reativar_usuario(
    usuario_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> UsuarioComCodigo:
    """Devolve o acesso ao usuario inativo."""
    usuario = UsuarioServico(db).reativar(usuario_id)
    return UsuarioComCodigo.model_validate(usuario)