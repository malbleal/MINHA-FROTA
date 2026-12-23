"""Schemas do anexo. O arquivo chega por upload; o corpo nao traz caminho.

O nome_arquivo segue 'categoria_data' com sufixo sequencial quando houver
mais de um, por exemplo abastecimento_2026-12-23_2.jpg.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.models.enums import CategoriaAnexo
from app.schemas.base import SchemaSaida


class AnexoSaida(SchemaSaida):
    id: int
    categoria: CategoriaAnexo
    abastecimento_id: int | None
    ocorrencia_id: int | None
    documento_id: int | None
    ordem_manutencao_id: int | None
    nome_arquivo: str
    nome_original: str
    content_type: str
    tamanho_bytes: int
    caminho: str
    usuario_id: int | None
    criado_em: datetime


class AnexoResumo(SchemaSaida):
    """Listagem enxuta, sem caminho interno."""

    id: int
    categoria: CategoriaAnexo
    nome_arquivo: str
    content_type: str
    tamanho_bytes: int = Field(ge=0)
    criado_em: datetime