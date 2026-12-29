"""Leituras do hodometro registradas fora de movimentacao e abastecimento."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LeituraHodometro(Base):
    """Leitura pontual do hodometro: cadastro inicial ou ajuste manual."""

    __tablename__ = "leitura_hodometro"

    id: Mapped[int] = mapped_column(primary_key=True)
    veiculo_id: Mapped[int] = mapped_column(ForeignKey("veiculo.id"), nullable=False)
    hodometro: Mapped[int] = mapped_column(Integer, nullable=False)
    origem: Mapped[str] = mapped_column(String(20), nullable=False)
    usuario_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    registrado_em: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )