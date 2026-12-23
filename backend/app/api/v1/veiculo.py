"""Rotas de veiculo. Escrita restrita ao gestor; leitura para qualquer perfil."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.models.enums import PerfilUsuario, StatusVeiculo
from app.models.usuario import Usuario
from app.schemas.common import Pagina
from app.schemas.veiculo import VeiculoAtualizar, VeiculoCriar, VeiculoSaida
from app.services.veiculo import VeiculoServico

router = APIRouter(prefix="/veiculos", tags=["veiculo"])

Gestor = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.GESTOR))]


@router.post(
    "",
    response_model=VeiculoSaida,
    status_code=status.HTTP_201_CREATED,
)
def criar_veiculo(
    dados: VeiculoCriar,
    db: Sessao,
    gestor: Gestor,
) -> VeiculoSaida:
    """Cadastra o veiculo e recusa placa ou renavam repetidos."""
    veiculo = VeiculoServico(db).criar(dados)
    return VeiculoSaida.model_validate(veiculo)


@router.get("", response_model=Pagina[VeiculoSaida])
def listar_veiculos(
    db: Sessao,
    usuario: UsuarioAtual,
    situacao: Annotated[StatusVeiculo | None, Query(alias="status")] = None,
    ativo: bool | None = None,
    unidade_id: int | None = None,
    placa: str | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[VeiculoSaida]:
    """Lista a frota com filtros e paginacao."""
    itens, total = VeiculoServico(db).listar(
        status=situacao,
        ativo=ativo,
        unidade_id=unidade_id,
        placa=placa,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    return Pagina[VeiculoSaida](
        itens=[VeiculoSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{veiculo_id}", response_model=VeiculoSaida)
def obter_veiculo(
    veiculo_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> VeiculoSaida:
    """Devolve o veiculo pelo identificador."""
    veiculo = VeiculoServico(db).obter(veiculo_id)
    return VeiculoSaida.model_validate(veiculo)


@router.patch("/{veiculo_id}", response_model=VeiculoSaida)
def atualizar_veiculo(
    veiculo_id: int,
    dados: VeiculoAtualizar,
    db: Sessao,
    gestor: Gestor,
) -> VeiculoSaida:
    """Altera apenas os campos enviados e recusa hodometro regressivo."""
    veiculo = VeiculoServico(db).atualizar(veiculo_id, dados)
    return VeiculoSaida.model_validate(veiculo)


@router.delete("/{veiculo_id}", response_model=VeiculoSaida)
def inativar_veiculo(
    veiculo_id: int,
    db: Sessao,
    gestor: Gestor,
) -> VeiculoSaida:
    """Inativa o veiculo sem apagar o registro."""
    veiculo = VeiculoServico(db).inativar(veiculo_id)
    return VeiculoSaida.model_validate(veiculo)