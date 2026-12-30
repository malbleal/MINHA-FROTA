"""Rotas do BI gerencial. Restrito a administrador e gestor."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import Sessao, exigir_perfis
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.bi import BiResumo, BiSaida
from app.services.bi import BiServico

router = APIRouter(prefix="/bi", tags=["bi"])

Gestor = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.GESTOR))]
Limite = Annotated[int, Query(ge=1, le=50)]


@router.get("", response_model=BiSaida)
def obter_bi(
    db: Sessao,
    usuario: Gestor,
    inicio: date | None = None,
    fim: date | None = None,
    limite: Limite = 10,
    veiculo_id: int | None = None,
) -> BiSaida:
    """Devolve resumo, serie diaria, quebras e rankings do periodo."""
    servico = BiServico(db)
    inicial, final = servico.periodo(inicio, fim)
    return servico.completo(inicial, final, limite, veiculo_id)


@router.get("/resumo", response_model=BiResumo)
def obter_resumo(
    db: Sessao,
    usuario: Gestor,
    inicio: date | None = None,
    fim: date | None = None,
    veiculo_id: int | None = None,
) -> BiResumo:
    """Devolve apenas os numeros consolidados do periodo."""
    servico = BiServico(db)
    inicial, final = servico.periodo(inicio, fim)
    return servico.resumo(inicial, final, veiculo_id)


@router.get("/exportar.csv", response_class=Response)
def exportar_bi(
    db: Sessao,
    usuario: Gestor,
    inicio: date | None = None,
    fim: date | None = None,
    veiculo_id: int | None = None,
) -> Response:
    """Baixa o BI do periodo em CSV separado por ponto e virgula."""
    servico = BiServico(db)
    inicial, final = servico.periodo(inicio, fim)
    conteudo = servico.csv(inicial, final, veiculo_id)
    nome = f"bi_{inicial.isoformat()}_{final.isoformat()}.csv"
    return Response(
        content=conteudo.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nome}"'},
    )