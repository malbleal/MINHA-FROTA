"""Regras de negocio da unidade (Matriz e filiais futuras)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NaoEncontrado
from app.models.unidade import Unidade
from app.repositories.unidade import UnidadeRepositorio


class UnidadeServico:
    """Orquestra as consultas da unidade sobre o repositorio."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.unidades = UnidadeRepositorio(db)

    def obter(self, unidade_id: int) -> Unidade:
        unidade = self.unidades.obter(unidade_id)
        if unidade is None:
            raise NaoEncontrado("Unidade nao encontrada.")
        return unidade

    def listar(self, *, ativo: bool | None = None) -> list[Unidade]:
        return list(self.unidades.listar(ativo=ativo))