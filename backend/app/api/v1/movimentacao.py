"""Rotas da movimentacao: solicitante pede e registra hodometros,
portaria aprova, recusa e confirma a entrega."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.core.errors import RegraNegada
from app.models.enums import PerfilUsuario, StatusMovimentacao
from app.models.usuario import Usuario
from app.schemas.base import SchemaSaida
from app.schemas.common import Pagina
from app.schemas.movimentacao import (
    AnotacaoCriar,
    AnotacaoSaida,
    MovimentacaoEncerrar,
    MovimentacaoIniciar,
    MovimentacaoSaida,
    MovimentacaoSolicitar,
)
from app.services.movimentacao import MovimentacaoServico

router = APIRouter(prefix="/movimentacoes", tags=["movimentacao"])

Solicitante = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.SOLICITANTE))]
Portaria = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.PORTARIA))]
Cancelamento = Annotated[
    Usuario,
    Depends(exigir_perfis(PerfilUsuario.SOLICITANTE, PerfilUsuario.PORTARIA)),
]


class AtrasadasSaida(SchemaSaida):
    """Quantidade de movimentacoes marcadas como atrasadas."""

    marcadas: int


@router.post(
    "",
    response_model=MovimentacaoSaida,
    status_code=status.HTTP_201_CREATED,
)
def solicitar_veiculo(
    dados: MovimentacaoSolicitar,
    db: Sessao,
    solicitante: Solicitante,
) -> MovimentacaoSaida:
    """Deixa a solicitacao pendente para a portaria aprovar."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.solicitar(
        dados,
        usuario_solicitante_id=solicitante.id,
    )
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/marcar-atrasadas", response_model=AtrasadasSaida)
def marcar_atrasadas(db: Sessao, portaria: Portaria) -> AtrasadasSaida:
    """Marca como atrasadas as movimentacoes abertas depois das 22h."""
    marcadas = MovimentacaoServico(db).marcar_atrasadas()
    return AtrasadasSaida(marcadas=marcadas)


@router.get("", response_model=Pagina[MovimentacaoSaida])
def listar_movimentacoes(
    db: Sessao,
    usuario: UsuarioAtual,
    veiculo_id: int | None = None,
    motorista_id: int | None = None,
    situacao: Annotated[StatusMovimentacao | None, Query(alias="status")] = None,
    atrasada: bool | None = None,
    inicio: datetime | None = None,
    fim: datetime | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[MovimentacaoSaida]:
    """Lista as movimentacoes com filtros e paginacao.

    O solicitante ve as proprias solicitacoes, incluindo entregues, recusadas e canceladas.
    """
    servico = MovimentacaoServico(db)
    usuario_solicitante_id = None
    if usuario.perfil == PerfilUsuario.SOLICITANTE:
        usuario_solicitante_id = usuario.id
    itens, total = servico.listar(
        veiculo_id=veiculo_id,
        motorista_id=motorista_id,
        usuario_solicitante_id=usuario_solicitante_id,
        status=situacao,
        atrasada=atrasada,
        inicio=inicio,
        fim=fim,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    servico.rotular(itens)
    return Pagina[MovimentacaoSaida](
        itens=[MovimentacaoSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{movimentacao_id}", response_model=MovimentacaoSaida)
def obter_movimentacao(
    movimentacao_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> MovimentacaoSaida:
    """Devolve a movimentacao pelo identificador."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.obter(movimentacao_id)
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/{movimentacao_id}/aprovar", response_model=MovimentacaoSaida)
def aprovar_movimentacao(
    movimentacao_id: int,
    db: Sessao,
    portaria: Portaria,
) -> MovimentacaoSaida:
    """Aceita a solicitacao pendente e reserva o veiculo para o solicitante."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.aprovar(
        movimentacao_id,
        usuario_portaria_id=portaria.id,
    )
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/{movimentacao_id}/iniciar", response_model=MovimentacaoSaida)
def iniciar_viagem(
    movimentacao_id: int,
    dados: MovimentacaoIniciar,
    db: Sessao,
    solicitante: Solicitante,
) -> MovimentacaoSaida:
    """Solicitante registra o hodometro inicial e comeca a viagem."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.iniciar(
        movimentacao_id,
        dados,
        usuario_id=solicitante.id,
        perfil=solicitante.perfil,
    )
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/{movimentacao_id}/encerrar", response_model=MovimentacaoSaida)
def encerrar_viagem(
    movimentacao_id: int,
    dados: MovimentacaoEncerrar,
    db: Sessao,
    solicitante: Solicitante,
) -> MovimentacaoSaida:
    """Solicitante registra o hodometro final; fica aguardando a portaria."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.encerrar(
        movimentacao_id,
        dados,
        usuario_id=solicitante.id,
        perfil=solicitante.perfil,
    )
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/{movimentacao_id}/confirmar-entrega", response_model=MovimentacaoSaida)
def confirmar_entrega(
    movimentacao_id: int,
    db: Sessao,
    portaria: Portaria,
) -> MovimentacaoSaida:
    """Confirma o recebimento do veiculo, que volta a ficar disponivel."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.confirmar_entrega(
        movimentacao_id,
        usuario_portaria_id=portaria.id,
    )
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/{movimentacao_id}/cancelar", response_model=MovimentacaoSaida)
def cancelar_movimentacao(
    movimentacao_id: int,
    db: Sessao,
    usuario: Cancelamento,
) -> MovimentacaoSaida:
    """Cancela a solicitacao pendente."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.cancelar(
        movimentacao_id,
        usuario_id=usuario.id,
        perfil=usuario.perfil,
    )
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post("/{movimentacao_id}/recusar", response_model=MovimentacaoSaida)
def recusar_movimentacao(
    movimentacao_id: int,
    db: Sessao,
    portaria: Portaria,
) -> MovimentacaoSaida:
    """Recusa a solicitacao pendente; o veiculo segue disponivel."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.recusar(movimentacao_id)
    servico.rotular(movimentacao)
    return MovimentacaoSaida.model_validate(movimentacao)


@router.post(
    "/{movimentacao_id}/anotacoes",
    response_model=AnotacaoSaida,
    status_code=status.HTTP_201_CREATED,
)
def anotar_movimentacao(
    movimentacao_id: int,
    dados: AnotacaoCriar,
    db: Sessao,
    portaria: Portaria,
) -> AnotacaoSaida:
    """Portaria registra uma anotacao na movimentacao."""
    anotacao = MovimentacaoServico(db).anotar(
        movimentacao_id,
        dados,
        usuario_id=portaria.id,
    )
    return AnotacaoSaida.model_validate(anotacao)


@router.get(
    "/{movimentacao_id}/anotacoes",
    response_model=list[AnotacaoSaida],
)
def listar_anotacoes_movimentacao(
    movimentacao_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> list[AnotacaoSaida]:
    """Lista as anotacoes da movimentacao; solicitante ve somente as proprias."""
    servico = MovimentacaoServico(db)
    movimentacao = servico.obter(movimentacao_id)
    if (
        usuario.perfil not in (
            PerfilUsuario.ADMINISTRADOR,
            PerfilUsuario.GESTOR,
            PerfilUsuario.PORTARIA,
        )
        and movimentacao.usuario_solicitante_id != usuario.id
    ):
        raise RegraNegada("Somente o solicitante da movimentacao pode ve-la.")
    anotacoes = servico.listar_anotacoes(movimentacao_id)
    return [AnotacaoSaida.model_validate(anotacao) for anotacao in anotacoes]