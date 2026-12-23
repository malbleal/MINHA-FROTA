"""Rotas da ordem de manutencao. Operacao exclusiva do gestor."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, exigir_perfis
from app.models.enums import PerfilUsuario, StatusOrdemManutencao
from app.models.usuario import Usuario
from app.schemas.common import Pagina
from app.schemas.manutencao import (
    ItemManutencaoCriar,
    ItemManutencaoSaida,
    OrdemManutencaoAlterarStatus,
    OrdemManutencaoCriar,
    OrdemManutencaoSaida,
)
from app.services.manutencao import ManutencaoServico

router = APIRouter(prefix="/manutencoes", tags=["manutencao"])

Gestor = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.GESTOR))]


@router.post(
    "",
    response_model=OrdemManutencaoSaida,
    status_code=status.HTTP_201_CREATED,
)
def abrir_ordem(
    dados: OrdemManutencaoCriar,
    db: Sessao,
    gestor: Gestor,
) -> OrdemManutencaoSaida:
    """Abre a ordem e coloca o veiculo em manutencao."""
    ordem = ManutencaoServico(db).abrir(dados, usuario_gestor_id=gestor.id)
    return OrdemManutencaoSaida.model_validate(ordem)


@router.get("", response_model=Pagina[OrdemManutencaoSaida])
def listar_ordens(
    db: Sessao,
    gestor: Gestor,
    veiculo_id: int | None = None,
    ocorrencia_id: int | None = None,
    situacao: Annotated[StatusOrdemManutencao | None, Query(alias="status")] = None,
    inicio: datetime | None = None,
    fim: datetime | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[OrdemManutencaoSaida]:
    """Lista as ordens com filtros e paginacao."""
    servico = ManutencaoServico(db)
    itens, total = servico.listar(
        veiculo_id=veiculo_id,
        ocorrencia_id=ocorrencia_id,
        status=situacao,
        inicio=inicio,
        fim=fim,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    return Pagina[OrdemManutencaoSaida](
        itens=[OrdemManutencaoSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{ordem_id}", response_model=OrdemManutencaoSaida)
def obter_ordem(ordem_id: int, db: Sessao, gestor: Gestor) -> OrdemManutencaoSaida:
    """Devolve uma ordem pelo identificador."""
    ordem = ManutencaoServico(db).obter(ordem_id)
    return OrdemManutencaoSaida.model_validate(ordem)


@router.get("/{ordem_id}/itens", response_model=list[ItemManutencaoSaida])
def listar_itens(
    ordem_id: int,
    db: Sessao,
    gestor: Gestor,
) -> list[ItemManutencaoSaida]:
    """Lista os itens da nota na ordem de inclusao."""
    itens = ManutencaoServico(db).listar_itens(ordem_id)
    return [ItemManutencaoSaida.model_validate(item) for item in itens]


@router.post(
    "/{ordem_id}/itens",
    response_model=ItemManutencaoSaida,
    status_code=status.HTTP_201_CREATED,
)
def adicionar_item(
    ordem_id: int,
    dados: ItemManutencaoCriar,
    db: Sessao,
    gestor: Gestor,
) -> ItemManutencaoSaida:
    """Inclui peca ou mao de obra e recalcula o total da ordem."""
    item = ManutencaoServico(db).adicionar_item(
        ordem_id,
        dados,
        usuario_gestor_id=gestor.id,
    )
    return ItemManutencaoSaida.model_validate(item)


@router.delete("/{ordem_id}/itens/{item_id}", response_model=OrdemManutencaoSaida)
def remover_item(
    ordem_id: int,
    item_id: int,
    db: Sessao,
    gestor: Gestor,
) -> OrdemManutencaoSaida:
    """Remove o item e devolve a ordem com o total recalculado."""
    ordem = ManutencaoServico(db).remover_item(ordem_id, item_id)
    return OrdemManutencaoSaida.model_validate(ordem)


@router.patch("/{ordem_id}/status", response_model=OrdemManutencaoSaida)
def alterar_status(
    ordem_id: int,
    dados: OrdemManutencaoAlterarStatus,
    db: Sessao,
    gestor: Gestor,
) -> OrdemManutencaoSaida:
    """Aplica a transicao permitida e ajusta o status do veiculo."""
    ordem = ManutencaoServico(db).alterar_status(
        ordem_id,
        dados,
        usuario_gestor_id=gestor.id,
    )
    return OrdemManutencaoSaida.model_validate(ordem)