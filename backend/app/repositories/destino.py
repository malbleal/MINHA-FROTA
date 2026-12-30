"""Consultas do catalogo de destinos e dos destinos das movimentacoes."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.destino import Destino, MovimentacaoDestino


class DestinoRepositorio:
    """Leitura e escrita do catalogo; o commit fica nos servicos."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def listar(self) -> list[Destino]:
        consulta = select(Destino).order_by(Destino.id)
        return list(self.db.execute(consulta).scalars())

    def obter(self, destino_id: int) -> Destino | None:
        return self.db.get(Destino, destino_id)

    def obter_por_nome(self, nome: str) -> Destino | None:
        consulta = select(Destino).where(
            func.lower(Destino.nome) == nome.strip().lower()
        )
        return self.db.execute(consulta).scalars().first()

    def criar(self, nome: str) -> Destino:
        destino = Destino(nome=nome)
        self.db.add(destino)
        self.db.flush()
        return destino

    def remover(self, destino: Destino) -> None:
        self.db.delete(destino)
        self.db.flush()

    def nomes_por_movimentacoes(self, ids: list[int]) -> dict[int, list[str]]:
        """Mapa movimentacao_id -> nomes de destino, na ordem gravada."""
        if not ids:
            return {}
        consulta = (
            select(
                MovimentacaoDestino.movimentacao_id,
                MovimentacaoDestino.id,
                MovimentacaoDestino.nome,
            )
            .where(MovimentacaoDestino.movimentacao_id.in_(ids))
            .order_by(MovimentacaoDestino.id)
        )
        saida: dict[int, list[str]] = {}
        for movimentacao_id, _id, nome in self.db.execute(consulta):
            saida.setdefault(int(movimentacao_id), []).append(str(nome))
        return saida