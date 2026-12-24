"""Abastecimento lancado pelo motorista durante o uso do veiculo."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import enum_type  # noqa: F401  (mantido para uso futuro)

if TYPE_CHECKING:
    from app.models.anexo import Anexo
    from app.models.motorista import Motorista
    from app.models.movimentacao import Movimentacao
    from app.models.usuario import Usuario
    from app.models.veiculo import Veiculo


class Abastecimento(Base):
    """Abastecimento vinculado obrigatoriamente a uma movimentacao em uso."""

    __tablename__ = "abastecimento"
    __table_args__ = (
        CheckConstraint("litros > 0", name="litros_positivo"),
        CheckConstraint("valor_total >= 0", name="valor_total_nao_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    movimentacao_id: Mapped[int] = mapped_column(
        ForeignKey("movimentacao.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    veiculo_id: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id", ondelete="RESTRICT"), nullable=False
    )
    motorista_id: Mapped[int] = mapped_column(
        ForeignKey("motorista.id", ondelete="RESTRICT"), nullable=False
    )
    litros: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    valor_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    valor_litro: Mapped[Decimal | None] = mapped_column(Numeric(10, 3), nullable=True)
    posto: Mapped[str | None] = mapped_column(String(120), nullable=True)
    hodometro: Mapped[int] = mapped_column(Integer, nullable=False)
    abastecido_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    movimentacao: Mapped["Movimentacao"] = relationship(
        back_populates="abastecimentos"
    )
    veiculo: Mapped["Veiculo"] = relationship()
    motorista: Mapped["Motorista"] = relationship(back_populates="abastecimentos")
    usuario: Mapped["Usuario | None"] = relationship()
    anexos: Mapped[list["Anexo"]] = relationship(back_populates="abastecimento")