"""Converte o upload multipart em ArquivoEntrada e limpa o que falhar."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from fastapi import File, UploadFile
from typing import Annotated

from app.core.config import get_settings
from app.core.errors import RegraNegada
from app.models.enums import CategoriaAnexo
from app.services.anexo import ArquivoEntrada
from app.services.armazenamento import ArmazenamentoArquivos

Arquivos = Annotated[list[UploadFile] | None, File()]


def preparar_arquivos(
    armazenamento: ArmazenamentoArquivos,
    categoria: CategoriaAnexo,
    uploads: Sequence[UploadFile] | None,
    *,
    referencia: datetime | None = None,
) -> list[ArquivoEntrada]:
    """Grava cada upload e devolve os metadados; sem arquivo devolve lista vazia."""
    lista = [item for item in (uploads or []) if item is not None]
    if not lista:
        return []

    limite = get_settings().upload_max_arquivos
    if len(lista) > limite:
        raise RegraNegada(f"Envie no maximo {limite} arquivos por requisicao.")

    preparados: list[ArquivoEntrada] = []
    try:
        for item in lista:
            preparados.append(
                armazenamento.salvar(
                    categoria=categoria,
                    nome_original=item.filename or "arquivo",
                    content_type=item.content_type or "",
                    conteudo=item.file.read(),
                    referencia=referencia,
                )
            )
    except Exception:
        descartar_arquivos(armazenamento, preparados)
        raise
    return preparados


def descartar_arquivos(
    armazenamento: ArmazenamentoArquivos,
    arquivos: Sequence[ArquivoEntrada],
) -> None:
    """Apaga do disco o que nao chegou a ser registrado no banco."""
    for arquivo in arquivos:
        armazenamento.remover(arquivo.caminho)