"""Acesso a dados do anexo compartilhado."""
from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.anexo import Anexo


class AnexoRepositorio:
    """Consultas e escritas da tabela anexo."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, anexo_id: int) -> Anexo | None:
        return self.db.get(Anexo, anexo_id)

    def nomes_com_prefixo(self, prefixo: str) -> list[str]:
        """Nomes ja gravados que comecam pelo prefixo informado."""
        consulta = select(Anexo.nome_arquivo).where(
            Anexo.nome_arquivo.like(f"{prefixo}%")
        )
        return list(self.db.execute(consulta).scalars().all())

    def listar_por_abastecimento(self, abastecimento_id: int) -> Sequence[Anexo]:
        consulta = (
            select(Anexo)
            .where(Anexo.abastecimento_id == abastecimento_id)
            .order_by(Anexo.id)
        )
        return self.db.execute(consulta).scalars().all()

    def listar_por_ocorrencia(self, ocorrencia_id: int) -> Sequence[Anexo]:
        consulta = (
            select(Anexo)
            .where(Anexo.ocorrencia_id == ocorrencia_id)
            .order_by(Anexo.id)
        )
        return self.db.execute(consulta).scalars().all()

    def listar_por_documento(self, documento_id: int) -> Sequence[Anexo]:
        consulta = (
            select(Anexo)
            .where(Anexo.documento_id == documento_id)
            .order_by(Anexo.id)
        )
        return self.db.execute(consulta).scalars().all()

    def listar_por_ordem_manutencao(self, ordem_manutencao_id: int) -> Sequence[Anexo]:
        consulta = (
            select(Anexo)
            .where(Anexo.ordem_manutencao_id == ordem_manutencao_id)
            .order_by(Anexo.id)
        )
        return self.db.execute(consulta).scalars().all()

    def criar(self, dados: dict) -> Anexo:
        anexo = Anexo(**dados)
        self.db.add(anexo)
        self.db.flush()
        return anexo