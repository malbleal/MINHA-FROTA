"""Schema da sessao: identifica o usuario dono do codigo de acesso."""
from __future__ import annotations

from app.models.enums import PerfilUsuario
from app.schemas.base import SchemaSaida


class SessaoSaida(SchemaSaida):
    """Usuario autenticado pelo cabecalho X-Codigo-Acesso."""

    id: int
    nome: str
    perfil: PerfilUsuario
    unidade_id: int | None
    motorista_id: int | None