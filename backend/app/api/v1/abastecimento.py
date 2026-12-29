"""Rotas de abastecimento: listagem, consulta e lancamento com comprovante."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Query, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.api.uploads import Arquivos, descartar_arquivos, preparar_arquivos
from app.models.enums import CategoriaAnexo, PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.abastecimento import AbastecimentoCriar, AbastecimentoSaida
from app.schemas.anexo import AnexoSaida
from app.schemas.common import Pagina
from app.services.abastecimento import AbastecimentoServico
from app.services.anexo import AnexoServico
from app.services.armazenamento import ArmazenamentoArquivos

router = APIRouter(prefix="/abastecimentos", tags=["abastecimento"])

Lancador = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.SOLICITANTE, PerfilUsuario.GESTOR))]


@router.post(
    "",
    response_model=AbastecimentoSaida,
    status_code=status.HTTP_201_CREATED,
)
def registrar_abastecimento(
    db: Sessao,
    motorista: Lancador,
    litros: Annotated[Decimal, Form(gt=0)],
    valor_total: Annotated[Decimal, Form(gt=0)],
    hodometro: Annotated[int, Form(ge=0)],
    abastecido_em: Annotated[datetime, Form()],
    arquivos: Arquivos = None,
    valor_litro: Annotated[Decimal | None, Form(gt=0)] = None,
    posto: Annotated[str | None, Form(max_length=120)] = None,
) -> AbastecimentoSaida:
    """Lanca o abastecimento na movimentacao em uso, com a foto do comprovante."""
    dados = AbastecimentoCriar(
        litros=litros,
        valor_total=valor_total,
        valor_litro=valor_litro,
        posto=posto,
        hodometro=hodometro,
        abastecido_em=abastecido_em,
    )

    armazenamento = ArmazenamentoArquivos()
    preparados = preparar_arquivos(
        armazenamento,
        CategoriaAnexo.ABASTECIMENTO,
        arquivos,
        referencia=abastecido_em,
    )
    try:
        abastecimento = AbastecimentoServico(db).registrar(
            dados,
            usuario_id=motorista.id,
            anexos=preparados,
            referencia=abastecido_em,
        )
    except Exception:
        descartar_arquivos(armazenamento, preparados)
        raise
    return AbastecimentoSaida.model_validate(abastecimento)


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
    """Lista os abastecimentos com filtros e paginacao.

    Solicitante ve somente os proprios registros.
    """
    usuario_filtro = None
    if usuario.perfil not in (
        PerfilUsuario.ADMINISTRADOR,
        PerfilUsuario.GESTOR,
        PerfilUsuario.PORTARIA,
    ):
        usuario_filtro = usuario.id
    itens, total = AbastecimentoServico(db).listar(
        veiculo_id=veiculo_id,
        motorista_id=motorista_id,
        movimentacao_id=movimentacao_id,
        inicio=inicio,
        fim=fim,
        usuario_id=usuario_filtro,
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


@router.get(
    "/{abastecimento_id}/anexos",
    response_model=list[AnexoSaida],
)
def listar_anexos_abastecimento(
    abastecimento_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> list[AnexoSaida]:
    """Lista os comprovantes do abastecimento na ordem de inclusao."""
    AbastecimentoServico(db).obter(abastecimento_id)
    anexos = AnexoServico(db).listar_por_abastecimento(abastecimento_id)
    return [AnexoSaida.model_validate(item) for item in anexos]