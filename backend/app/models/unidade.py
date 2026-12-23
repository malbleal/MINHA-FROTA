"""Unidade organizacional do Minha Frota."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.motorista import Motorista
    from app.models.usuario import Usuario
    from app.models.veiculo import Veiculo


class Unidade(Base, TimestampMixin):
    """Unidade da frota. Hoje existe apenas a Matriz."""

    __tablename__ = "unidade"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="unidade")
    motoristas: Mapped[list["Motorista"]] = relationship(back_populates="unidade")
    veiculos: Mapped[list["Veiculo"]] = relationship(back_populates="unidade")