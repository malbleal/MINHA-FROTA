"""Rotas de abastecimento. O lancamento depende da camada de upload."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import Sessao, UsuarioAtual
from app.schemas.abastecimento import AbastecimentoSaida
from app.schemas.common import Pagina
from app.services.abastecimento import AbastecimentoServico

router = APIRouter(prefix="/abastecimentos", tags=["abastecimento"])


@router.get("", response_model=Pagina[AbastecimentoSaida])
def listar_abastecimentos(
    db: Sessao,
    usuario: UsuarioAtual,
    veiculo_id: int | None = None,
    motorista_id: int | None = None,
    movimentacao_id: int | None = None,
    inicio: datetime | None = None,
    fim: datetime | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[AbastecimentoSaida]:
    """Lista os abastecimentos com filtros e paginacao."""
    itens, total = AbastecimentoServico(db).listar(
        veiculo_id=veiculo_id,
        motorista_id=motorista_id,
        movimentacao_id=movimentacao_id,
        inicio=inicio,
        fim=fim,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    return Pagina[AbastecimentoSaida](
        itens=[AbastecimentoSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{abastecimento_id}", response_model=AbastecimentoSaida)
def obter_abastecimento(
    abastecimento_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> AbastecimentoSaida:
    """Devolve o abastecimento pelo identificador."""
    abastecimento = AbastecimentoServico(db).obter(abastecimento_id)
    return AbastecimentoSaida.model_validate(abastecimento)