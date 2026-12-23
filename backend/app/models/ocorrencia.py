"""Ocorrencia registrada pelo motorista e vinculada pela portaria."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import StatusOcorrencia, TipoOcorrencia, enum_type

if TYPE_CHECKING:
    from app.models.anexo import Anexo
    from app.models.motorista import Motorista
    from app.models.movimentacao import Movimentacao
    from app.models.ordem_manutencao import OrdemManutencao
    from app.models.usuario import Usuario
    from app.models.veiculo import Veiculo


class Ocorrencia(Base, TimestampMixin):
    """Ocorrencia do veiculo, com vinculo posterior feito pela portaria."""

    __tablename__ = "ocorrencia"
    __table_args__ = (Index("ix_ocorrencia_veiculo", "veiculo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    veiculo_id: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id", ondelete="RESTRICT"), nullable=False
    )
    movimentacao_id: Mapped[int | None] = mapped_column(
        ForeignKey("movimentacao.id", ondelete="SET NULL"), nullable=True
    )
    motorista_id: Mapped[int] = mapped_column(
        ForeignKey("motorista.id", ondelete="RESTRICT"), nullable=False
    )
    tipo: Mapped[TipoOcorrencia] = mapped_column(
        enum_type(TipoOcorrencia, "tipo_ocorrencia"), nullable=False
    )
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[StatusOcorrencia] = mapped_column(
        enum_type(StatusOcorrencia, "status_ocorrencia"),
        nullable=False,
        default=StatusOcorrencia.ABERTA,
        server_default=StatusOcorrencia.ABERTA.value,
    )
    registrada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    usuario_vinculo_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    vinculada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    veiculo: Mapped["Veiculo"] = relationship(back_populates="ocorrencias")
    movimentacao: Mapped["Movimentacao | None"] = relationship(
        back_populates="ocorrencias"
    )
    motorista: Mapped["Motorista"] = relationship(back_populates="ocorrencias")
    usuario_vinculo: Mapped["Usuario | None"] = relationship(
        foreign_keys=[usuario_vinculo_id]
    )
    anexos: Mapped[list["Anexo"]] = relationship(back_populates="ocorrencia")
    ordens_manutencao: Mapped[list["OrdemManutencao"]] = relationship(
        back_populates="ocorrencia"
    )