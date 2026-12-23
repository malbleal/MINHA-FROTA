"""Rota da sessao: confirma o codigo de acesso e devolve o perfil."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import UsuarioAtual
from app.schemas.sessao import SessaoSaida

router = APIRouter(prefix="/sessao", tags=["sessao"])


@router.get("", response_model=SessaoSaida)
def obter_sessao(usuario: UsuarioAtual) -> SessaoSaida:
    """Devolve o usuario autenticado para a tela montar as permissoes."""
    motorista = usuario.motorista
    return SessaoSaida(
        id=usuario.id,
        nome=usuario.nome,
        perfil=usuario.perfil,
        unidade_id=usuario.unidade_id,
        motorista_id=motorista.id if motorista is not None else None,
    )