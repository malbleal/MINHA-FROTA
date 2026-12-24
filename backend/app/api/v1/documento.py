"""Rotas do documento do veiculo. Escrita restrita a administrador e gestor."""
from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import Sessao, UsuarioAtual, exigir_perfis
from app.api.uploads import Arquivos, preparar_arquivos
from app.models.enums import CategoriaAnexo, PerfilUsuario, TipoDocumento
from app.models.usuario import Usuario
from app.schemas.anexo import AnexoSaida
from app.schemas.common import Pagina
from app.schemas.documento import DocumentoAtualizar, DocumentoCriar, DocumentoSaida
from app.services.armazenamento import ArmazenamentoArquivos
from app.services.documento import DocumentoServico

router = APIRouter(prefix="/documentos", tags=["documento"])

Cadastro = Annotated[Usuario, Depends(exigir_perfis(PerfilUsuario.GESTOR))]


@router.post(
    "",
    response_model=DocumentoSaida,
    status_code=status.HTTP_201_CREATED,
)
def criar_documento(
    dados: DocumentoCriar,
    db: Sessao,
    gestor: Cadastro,
) -> DocumentoSaida:
    """Cadastra o documento e recusa validade anterior a emissao."""
    documento = DocumentoServico(db).criar(dados)
    return DocumentoSaida.model_validate(documento)


@router.get("", response_model=Pagina[DocumentoSaida])
def listar_documentos(
    db: Sessao,
    usuario: UsuarioAtual,
    veiculo_id: int | None = None,
    tipo: TipoDocumento | None = None,
    ativo: bool | None = None,
    validade_ate: date | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[DocumentoSaida]:
    """Lista os documentos; validade_ate filtra vencidos e a vencer."""
    itens, total = DocumentoServico(db).listar(
        veiculo_id=veiculo_id,
        tipo=tipo,
        ativo=ativo,
        validade_ate=validade_ate,
        limite=tamanho,
        deslocamento=(pagina - 1) * tamanho,
    )
    return Pagina[DocumentoSaida](
        itens=[DocumentoSaida.model_validate(item) for item in itens],
        total=total,
        pagina=pagina,
        tamanho=tamanho,
    )


@router.get("/{documento_id}", response_model=DocumentoSaida)
def obter_documento(
    documento_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> DocumentoSaida:
    """Devolve um documento pelo identificador."""
    documento = DocumentoServico(db).obter(documento_id)
    return DocumentoSaida.model_validate(documento)


@router.patch("/{documento_id}", response_model=DocumentoSaida)
def atualizar_documento(
    documento_id: int,
    dados: DocumentoAtualizar,
    db: Sessao,
    gestor: Cadastro,
) -> DocumentoSaida:
    """Altera apenas os campos enviados."""
    documento = DocumentoServico(db).atualizar(documento_id, dados)
    return DocumentoSaida.model_validate(documento)


@router.delete("/{documento_id}", response_model=DocumentoSaida)
def inativar_documento(
    documento_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> DocumentoSaida:
    """Inativa o documento sem apagar o registro."""
    documento = DocumentoServico(db).inativar(documento_id)
    return DocumentoSaida.model_validate(documento)


@router.post("/{documento_id}/reativar", response_model=DocumentoSaida)
def reativar_documento(
    documento_id: int,
    db: Sessao,
    gestor: Cadastro,
) -> DocumentoSaida:
    """Devolve o documento inativo ao cadastro ativo."""
    documento = DocumentoServico(db).reativar(documento_id)
    return DocumentoSaida.model_validate(documento)


@router.post(
    "/{documento_id}/anexos",
    response_model=list[AnexoSaida],
    status_code=status.HTTP_201_CREATED,
)
def anexar_documento(
    documento_id: int,
    db: Sessao,
    gestor: Cadastro,
    arquivos: Arquivos = None,
) -> list[AnexoSaida]:
    """Grava os arquivos enviados e vincula ao documento."""
    entradas = preparar_arquivos(
        ArmazenamentoArquivos(),
        CategoriaAnexo.DOCUMENTO,
        arquivos,
    )
    registrados = DocumentoServico(db).anexar(
        documento_id,
        entradas,
        usuario_id=gestor.id,
    )
    return [AnexoSaida.model_validate(item) for item in registrados]


@router.get("/{documento_id}/anexos", response_model=list[AnexoSaida])
def listar_anexos_documento(
    documento_id: int,
    db: Sessao,
    usuario: UsuarioAtual,
) -> list[AnexoSaida]:
    """Lista os anexos do documento."""
    anexos = DocumentoServico(db).listar_anexos(documento_id)
    return [AnexoSaida.model_validate(item) for item in anexos]