"""Rotas do painel de indicadores. Leitura para qualquer perfil autenticado."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import Sessao, UsuarioAtual
from app.schemas.painel import PainelIndicadores, PainelSaida, PainelTotais
from app.services.painel import PainelServico

router = APIRouter(prefix="/painel", tags=["painel"])


@router.get("", response_model=PainelSaida)
def obter_painel(
    db: Sessao,
    usuario: UsuarioAtual,
    recentes: Annotated[int, Query(ge=1, le=50)] = 10,
) -> PainelSaida:
    """Devolve indicadores, alertas e as ultimas movimentacoes."""
    return PainelServico(db).resumo(recentes=recentes)


@router.get("/indicadores", response_model=PainelIndicadores)
def obter_indicadores(
    db: Sessao,
    usuario: UsuarioAtual,
) -> PainelIndicadores:
    """Devolve apenas os numeros dos cartoes."""
    return PainelServico(db).indicadores()


@router.get("/totais", response_model=PainelTotais)
def obter_totais(
    db: Sessao,
    usuario: UsuarioAtual,
) -> PainelTotais:
    """Devolve a contagem por status de cada entidade operacional."""
    return PainelServico(db).totais()