"""Motorista da frota e seu vinculo opcional com um usuario do app."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.abastecimento import Abastecimento
    from app.models.movimentacao import Movimentacao
    from app.models.ocorrencia import Ocorrencia
    from app.models.unidade import Unidade
    from app.models.usuario import Usuario


class Motorista(Base, TimestampMixin):
    """Motorista cadastrado, com CNH e validade controladas."""

    __tablename__ = "motorista"

    id: Mapped[int] = mapped_column(primary_key=True)
    unidade_id: Mapped[int | None] = mapped_column(
        ForeignKey("unidade.id", ondelete="SET NULL"), nullable=True, index=True
    )
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    cpf: Mapped[str] = mapped_column(String(11), unique=True, nullable=False)
    cnh_numero: Mapped[str] = mapped_column(String(20), nullable=False)
    cnh_categoria: Mapped[str] = mapped_column(String(5), nullable=False)
    cnh_validade: Mapped[date] = mapped_column(Date, nullable=False)
    telefone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    unidade: Mapped["Unidade | None"] = relationship(back_populates="motoristas")
    usuario: Mapped["Usuario | None"] = relationship(back_populates="motorista")
    movimentacoes: Mapped[list["Movimentacao"]] = relationship(
        back_populates="motorista"
    )
    abastecimentos: Mapped[list["Abastecimento"]] = relationship(
        back_populates="motorista"
    )
    ocorrencias: Mapped[list["Ocorrencia"]] = relationship(back_populates="motorista")