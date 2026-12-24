"""Rotas de unidade. Leitura para qualquer perfil."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import Sessao, UsuarioAtual
from app.repositories.unidade import UnidadeRepositorio
from app.schemas.unidade import UnidadeSaida

router = APIRouter(prefix="/unidades", tags=["unidade"])


@router.get("", response_model=list[UnidadeSaida])
def listar_unidades(
    db: Sessao,
    usuario: UsuarioAtual,
    ativo: bool | None = None,
) -> list[UnidadeSaida]:
    """Lista as unidades usadas nos selects de cadastro."""
    itens = UnidadeRepositorio(db).listar(ativo=ativo)
    return [UnidadeSaida.model_validate(item) for item in itens]