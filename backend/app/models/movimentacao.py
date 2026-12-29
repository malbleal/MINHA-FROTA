"""Movimentacao do veiculo: eixo do fluxo de uso da frota."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import StatusMovimentacao, enum_type

if TYPE_CHECKING:
    from app.models.abastecimento import Abastecimento
    from app.models.anotacao_movimentacao import AnotacaoMovimentacao
    from app.models.motorista import Motorista
    from app.models.ocorrencia import Ocorrencia
    from app.models.usuario import Usuario
    from app.models.veiculo import Veiculo
    from app.models.vistoria import Vistoria


class Movimentacao(Base, TimestampMixin):
    """Solicitacao, viagem e entrega de um veiculo por um solicitante."""

    __tablename__ = "movimentacao"
    __table_args__ = (
        CheckConstraint(
            "hodometro_retorno IS NULL OR hodometro_saida IS NULL "
            "OR hodometro_retorno >= hodometro_saida",
            name="hodometro_retorno_maior",
        ),
        Index("ix_movimentacao_veiculo_status", "veiculo_id", "status"),
        Index("ix_movimentacao_status_solicitada", "status", "solicitada_em"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    veiculo_id: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id", ondelete="RESTRICT"), nullable=False
    )
    motorista_id: Mapped[int] = mapped_column(
        ForeignKey("motorista.id", ondelete="RESTRICT"), nullable=False
    )
    usuario_solicitante_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False
    )
    usuario_portaria_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[StatusMovimentacao] = mapped_column(
        enum_type(StatusMovimentacao, "status_movimentacao"),
        nullable=False,
        default=StatusMovimentacao.PENDENTE,
        server_default=StatusMovimentacao.PENDENTE.value,
    )
    solicitada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    liberada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    encerrada_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    hodometro_saida: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hodometro_retorno: Mapped[int | None] = mapped_column(Integer, nullable=True)
    atrasada: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )

    veiculo: Mapped["Veiculo"] = relationship(back_populates="movimentacoes")
    motorista: Mapped["Motorista"] = relationship(back_populates="movimentacoes")
    usuario_solicitante: Mapped["Usuario"] = relationship(
        back_populates="movimentacoes_solicitadas",
        foreign_keys=[usuario_solicitante_id],
    )
    usuario_portaria: Mapped["Usuario | None"] = relationship(
        back_populates="movimentacoes_liberadas",
        foreign_keys=[usuario_portaria_id],
    )
    vistorias: Mapped[list["Vistoria"]] = relationship(back_populates="movimentacao")
    abastecimentos: Mapped[list["Abastecimento"]] = relationship(
        back_populates="movimentacao"
    )
    ocorrencias: Mapped[list["Ocorrencia"]] = relationship(
        back_populates="movimentacao"
    )
    anotacoes: Mapped[list["AnotacaoMovimentacao"]] = relationship(
        back_populates="movimentacao"
    )