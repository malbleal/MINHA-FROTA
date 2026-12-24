"""Rotas de motorista. Escrita restrita ao gestor; leitura para qualquer perfil."""
from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.common import Pagina
from app.schemas.motorista import (
    MotoristaAtualizar,
    MotoristaCriar,
    MotoristaDetalhe,
    MotoristaSaida,
)
from app.services.motorista import MotoristaServico

router = APIRouter(prefix="/motoristas", tags=["motorista"])

Cadastro = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.GESTOR))]


@router.post(
    "",
    response_model=MotoristaDetalhe,
    status_code=status.HTTP_201_CREATED,
)
def criar_motorista(
    dados: MotoristaCriar,
    db: Sessao,
    gestor: Cadastro,
) -> MotoristaDetalhe:
    """Cadastra o motorista e recusa CPF repetido."""
    motorista = MotoristaServico(db).criar(dados)
    return MotoristaDetalhe.model_validate(motorista)


@router.get("", response_model=Pagina[MotoristaSaida])
def listar_motoristas(
    db: Sessao,
    usuario: UsuarioAtual,
    ativo: bool | None = None,
    unidade_id: int | None = None,
    nome: str | None = None,
    cnh_ate: date | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[MotoristaSaida]:
    """Lista os motoristas; cnh_ate filtra por validade limite."""
    itens, total = MotoristaServico(db).listar(
        ativo=ativo,
        unidade_id=unidade_id,
        nome=nome,
        cnh_ate=cnh_ate,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    return Pagina[MotoristaSaida](
        itens=[MotoristaSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{motorista_id}", response_model=MotoristaDetalhe)
def obter_motorista(
    motorista_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> MotoristaDetalhe:
    """Devolve o motorista com CPF e numero da CNH."""
    motorista = MotoristaServico(db).obter(motorista_id)
    return MotoristaDetalhe.model_validate(motorista)


@router.patch("/{motorista_id}", response_model=MotoristaDetalhe)
def atualizar_motorista(
    motorista_id: int,
    dados: MotoristaAtualizar,
    db: Sessao,
    gestor: Cadastro,
) -> MotoristaDetalhe:
    """Altera apenas os campos enviados."""
    motorista = MotoristaServico(db).atualizar(motorista_id, dados)
    return MotoristaDetalhe.model_validate(motorista)


@router.delete("/{motorista_id}", response_model=MotoristaSaida)
def inativar_motorista(
    motorista_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> MotoristaSaida:
    """Inativa o motorista sem apagar o registro."""
    motorista = MotoristaServico(db).inativar(motorista_id)
    return MotoristaSaida.model_validate(motorista)


@router.post("/{motorista_id}/reativar", response_model=MotoristaSaida)
def reativar_motorista(
    motorista_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> MotoristaSaida:
    """Devolve o motorista inativo ao cadastro ativo."""
    motorista = MotoristaServico(db).reativar(motorista_id)
    return MotoristaSaida.model_validate(motorista)