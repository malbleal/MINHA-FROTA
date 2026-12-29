"""Rotas da vistoria: um checklist por momento, sob a movimentacao."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.vistoria import VistoriaCriar, VistoriaSaida
from app.services.vistoria import VistoriaServico

router = APIRouter(prefix="/movimentacoes", tags=["vistoria"])

Vistoriador = Annotated[
    Usuario,
    Depends(exigir_perfis(PerfilUsuario.SOLICITANTE, PerfilUsuario.PORTARIA)),
]


@router.post(
    "/{movimentacao_id}/vistorias",
    response_model=VistoriaSaida,
    status_code=status.HTTP_201_CREATED,
)
def registrar_vistoria(
    movimentacao_id: int,
    dados: VistoriaCriar,
    db: Sessao,
    usuario: Vistoriador,
) -> VistoriaSaida:
    """Registra o checklist de saida ou de retorno da movimentacao."""
    vistoria = VistoriaServico(db).registrar(
        movimentacao_id,
        dados,
        usuario_id=usuario.id,
    )
    return VistoriaSaida.model_validate(vistoria)


@router.get(
    "/{movimentacao_id}/vistorias",
    response_model=list[VistoriaSaida],
)
def listar_vistorias(
    movimentacao_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> list[VistoriaSaida]:
    """Lista os checklists da movimentacao na ordem de inclusao."""
    vistorias = VistoriaServico(db).listar(movimentacao_id)
    return [VistoriaSaida.model_validate(item) for item in vistorias]