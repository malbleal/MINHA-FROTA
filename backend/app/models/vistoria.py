"""Vistoria de saida e de retorno do veiculo."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import FracaoTanque, MomentoVistoria, enum_type

if TYPE_CHECKING:
    from app.models.movimentacao import Movimentacao
    from app.models.usuario import Usuario


class Vistoria(Base):
    """Checklist de cinco itens, registrado na saida e no retorno."""

    __tablename__ = "vistoria"
    __table_args__ = (
        UniqueConstraint("movimentacao_id", "momento"),
        CheckConstraint(
            "(tem_avarias = false AND avarias_descricao IS NULL) "
            "OR (tem_avarias = true AND avarias_descricao IS NOT NULL)",
            name="avarias_coerente",
        ),
        CheckConstraint(
            "(tanque_cheio = true AND fracao_tanque IS NULL) "
            "OR (tanque_cheio = false AND fracao_tanque IS NOT NULL)",
            name="tanque_coerente",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    movimentacao_id: Mapped[int] = mapped_column(
        ForeignKey("movimentacao.id", ondelete="CASCADE"), nullable=False, index=True
    )
    momento: Mapped[MomentoVistoria] = mapped_column(
        enum_type(MomentoVistoria, "momento_vistoria"), nullable=False
    )
    pneus_ok: Mapped[bool] = mapped_column(Boolean, nullable=False)
    luzes_ok: Mapped[bool] = mapped_column(Boolean, nullable=False)
    fluidos_ok: Mapped[bool] = mapped_column(Boolean, nullable=False)
    tem_avarias: Mapped[bool] = mapped_column(Boolean, nullable=False)
    avarias_descricao: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tanque_cheio: Mapped[bool] = mapped_column(Boolean, nullable=False)
    fracao_tanque: Mapped[FracaoTanque | None] = mapped_column(
        enum_type(FracaoTanque, "fracao_tanque"), nullable=True
    )
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    movimentacao: Mapped["Movimentacao"] = relationship(back_populates="vistorias")
    usuario: Mapped["Usuario | None"] = relationship()