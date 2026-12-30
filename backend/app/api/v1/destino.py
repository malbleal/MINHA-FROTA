"""Rotas do catalogo de destinos. Consulta liberada; cadastro so ao administrador."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import Sessao, exigir_perfis
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.destino import DestinoAtualizar, DestinoCriar, DestinoSaida
from app.services.destino import DestinoServico

router = APIRouter(prefix="/destinos", tags=["destinos"])

Autenticado = Annotated[
    Usuario,
    Depends(
        exigir_perfis(
            PerfilUsuario.ADMINISTRADOR,
            PerfilUsuario.GESTOR,
            PerfilUsuario.PORTARIA,
            PerfilUsuario.SOLICITANTE,
        )
    ),
]
Administrador = Annotated[
    Usuario, Depends(exigir_perfis(PerfilUsuario.ADMINISTRADOR))
]


@router.get("", response_model=list[DestinoSaida])
def listar_destinos(db: Sessao, usuario: Autenticado) -> list[DestinoSaida]:
    """Opcoes de destino exibidas na solicitacao do veiculo."""
    return DestinoServico(db).listar()


@router.post("", response_model=DestinoSaida, status_code=201)
def criar_destino(
    db: Sessao, usuario: Administrador, dados: DestinoCriar
) -> DestinoSaida:
    """Cadastra um novo destino no catalogo (administrador)."""
    return DestinoServico(db).criar(dados.nome)


@router.patch("/{destino_id}", response_model=DestinoSaida)
def renomear_destino(
    db: Sessao, usuario: Administrador, destino_id: int, dados: DestinoAtualizar
) -> DestinoSaida:
    """Renomeia um destino do catalogo (administrador)."""
    return DestinoServico(db).renomear(destino_id, dados.nome)


@router.delete("/{destino_id}", status_code=204)
def remover_destino(
    db: Sessao, usuario: Administrador, destino_id: int
) -> None:
    """Remove o destino do catalogo; movimentacoes antigas mantem o nome."""
    DestinoServico(db).remover(destino_id)