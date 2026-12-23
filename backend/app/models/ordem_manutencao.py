"""Ordem de manutencao aberta exclusivamente pelo gestor."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import StatusOrdemManutencao, enum_type

if TYPE_CHECKING:
    from app.models.anexo import Anexo
    from app.models.item_manutencao import ItemManutencao
    from app.models.ocorrencia import Ocorrencia
    from app.models.usuario import Usuario
    from app.models.veiculo import Veiculo


class OrdemManutencao(Base, TimestampMixin):
    """Ordem de manutencao com itens de peca e mao de obra."""

    __tablename__ = "ordem_manutencao"

    id: Mapped[int] = mapped_column(primary_key=True)
    veiculo_id: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    ocorrencia_id: Mapped[int | None] = mapped_column(
        ForeignKey("ocorrencia.id", ondelete="SET NULL"), nullable=True
    )
    usuario_gestor_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[StatusOrdemManutencao] = mapped_column(
        enum_type(StatusOrdemManutencao, "status_ordem_manutencao"),
        nullable=False,
        default=StatusOrdemManutencao.ABERTA,
        server_default=StatusOrdemManutencao.ABERTA.value,
    )
    aberta_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    concluida_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    valor_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=0, server_default=text("0")
    )
    observacao: Mapped[str | None] = mapped_column(String(255), nullable=True)

    veiculo: Mapped["Veiculo"] = relationship(back_populates="ordens_manutencao")
    ocorrencia: Mapped["Ocorrencia | None"] = relationship(
        back_populates="ordens_manutencao"
    )
    usuario_gestor: Mapped["Usuario"] = relationship()
    itens: Mapped[list["ItemManutencao"]] = relationship(
        back_populates="ordem_manutencao", cascade="all, delete-orphan"
    )
    anexos: Mapped[list["Anexo"]] = relationship(back_populates="ordem_manutencao")