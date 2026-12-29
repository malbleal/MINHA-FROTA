"""Rotas de ocorrencia: motorista registra, portaria vincula e muda status."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.api.uploads import Arquivos, descartar_arquivos, preparar_arquivos
from app.models.enums import (
    CategoriaAnexo,
    PerfilUsuario,
    StatusOcorrencia,
    TipoOcorrencia,
)
from app.models.usuario import Usuario
from app.schemas.anexo import AnexoSaida
from app.schemas.common import Pagina
from app.schemas.ocorrencia import (
    OcorrenciaAlterarStatus,
    OcorrenciaCriar,
    OcorrenciaSaida,
    OcorrenciaVincular,
)
from app.services.armazenamento import ArmazenamentoArquivos
from app.services.ocorrencia import OcorrenciaServico

router = APIRouter(prefix="/ocorrencias", tags=["ocorrencia"])

Registrante = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.SOLICITANTE))]
Portaria = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.PORTARIA))]
Anexador = Annotated[
    Usuario,
    Depends(exigir_perfis(PerfilUsuario.SOLICITANTE, PerfilUsuario.PORTARIA)),
]


@router.post(
    "",
    response_model=OcorrenciaSaida,
    status_code=status.HTTP_201_CREATED,
)
def registrar_ocorrencia(
    dados: OcorrenciaCriar,
    db: Sessao,
    usuario: Registrante,
) -> OcorrenciaSaida:
    """Registra a ocorrencia do motorista; as fotos entram pela rota de anexos."""
    ocorrencia = OcorrenciaServico(db).registrar(dados, usuario_id=usuario.id)
    return OcorrenciaSaida.model_validate(ocorrencia)


@router.get("", response_model=Pagina[OcorrenciaSaida])
def listar_ocorrencias(
    db: Sessao,
    usuario: UsuarioAtual,
    veiculo_id: int | None = None,
    motorista_id: int | None = None,
    movimentacao_id: int | None = None,
    tipo: TipoOcorrencia | None = None,
    situacao: Annotated[StatusOcorrencia | None, Query(alias="status")] = None,
    inicio: datetime | None = None,
    fim: datetime | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[OcorrenciaSaida]:
    """Lista as ocorrencias com filtros e paginacao.

    Solicitante ve somente as proprias ocorrencias.
    """
    usuario_filtro = None
    if usuario.perfil not in (
        PerfilUsuario.ADMINISTRADOR,
        PerfilUsuario.GESTOR,
        PerfilUsuario.PORTARIA,
    ):
        usuario_filtro = usuario.id
    itens, total = OcorrenciaServico(db).listar(
        veiculo_id=veiculo_id,
        motorista_id=motorista_id,
        movimentacao_id=movimentacao_id,
        tipo=tipo,
        status=situacao,
        inicio=inicio,
        fim=fim,
        usuario_id=usuario_filtro,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    OcorrenciaServico(db).rotular(itens)
    return Pagina[OcorrenciaSaida](
        itens=[OcorrenciaSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{ocorrencia_id}", response_model=OcorrenciaSaida)
def obter_ocorrencia(
    ocorrencia_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> OcorrenciaSaida:
    """Devolve a ocorrencia pelo identificador."""
    ocorrencia = OcorrenciaServico(db).obter(ocorrencia_id)
    return OcorrenciaSaida.model_validate(ocorrencia)


@router.post(
    "/{ocorrencia_id}/anexos",
    response_model=list[AnexoSaida],
    status_code=status.HTTP_201_CREATED,
)
def anexar_ocorrencia(
    ocorrencia_id: int,
    db: Sessao,
    usuario: Anexador,
    arquivos: Arquivos = None,
) -> list[AnexoSaida]:
    """Anexa uma ou mais fotos a ocorrencia, sem limite de quantidade."""
    armazenamento = ArmazenamentoArquivos()
    preparados = preparar_arquivos(
        armazenamento,
        CategoriaAnexo.OCORRENCIA,
        arquivos,
    )
    try:
        anexos = OcorrenciaServico(db).anexar(
            ocorrencia_id,
            preparados,
            usuario_id=usuario.id,
        )
    except Exception:
        descartar_arquivos(armazenamento, preparados)
        raise
    return [AnexoSaida.model_validate(item) for item in anexos]


@router.get(
    "/{ocorrencia_id}/anexos",
    response_model=list[AnexoSaida],
)
def listar_anexos_ocorrencia(
    ocorrencia_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> list[AnexoSaida]:
    """Lista as fotos da ocorrencia na ordem de inclusao."""
    anexos = OcorrenciaServico(db).listar_anexos(ocorrencia_id)
    return [AnexoSaida.model_validate(item) for item in anexos]


@router.post("/{ocorrencia_id}/vincular", response_model=OcorrenciaSaida)
def vincular_ocorrencia(
    ocorrencia_id: int,
    dados: OcorrenciaVincular,
    db: Sessao,
    portaria: Portaria,
) -> OcorrenciaSaida:
    """Portaria vincula a ocorrencia a uma movimentacao."""
    ocorrencia = OcorrenciaServico(db).vincular(
        ocorrencia_id,
        dados,
        usuario_id=portaria.id,
    )
    return OcorrenciaSaida.model_validate(ocorrencia)


@router.patch("/{ocorrencia_id}/status", response_model=OcorrenciaSaida)
def alterar_status_ocorrencia(
    ocorrencia_id: int,
    dados: OcorrenciaAlterarStatus,
    db: Sessao,
    portaria: Portaria,
) -> OcorrenciaSaida:
    """Aplica a transicao permitida de status da ocorrencia."""
    ocorrencia = OcorrenciaServico(db).alterar_status(
        ocorrencia_id,
        dados,
        usuario_id=portaria.id,
    )
    return OcorrenciaSaida.model_validate(ocorrencia)