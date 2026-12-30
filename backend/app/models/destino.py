"""Catalogo de destinos e destino informado em cada solicitacao."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Destino(Base):
    """Opcao de destino gerenciada pelo administrador."""

    __tablename__ = "destino"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MovimentacaoDestino(Base):
    """Destino(s) escolhido(s) na solicitacao, gravado pelo nome da epoca."""

    __tablename__ = "movimentacao_destino"

    id: Mapped[int] = mapped_column(primary_key=True)
    movimentacao_id: Mapped[int] = mapped_column(
        ForeignKey("movimentacao.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )