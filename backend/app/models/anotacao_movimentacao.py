"""Anotacao da portaria na movimentacao, preservando historico."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.movimentacao import Movimentacao
    from app.models.usuario import Usuario


class AnotacaoMovimentacao(Base):
    """Texto livre escrito pela portaria, com autor e data."""

    __tablename__ = "anotacao_movimentacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    movimentacao_id: Mapped[int] = mapped_column(
        ForeignKey("movimentacao.id", ondelete="CASCADE"), nullable=False, index=True
    )
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    movimentacao: Mapped["Movimentacao"] = relationship(back_populates="anotacoes")
    usuario: Mapped["Usuario | None"] = relationship(back_populates="anotacoes")