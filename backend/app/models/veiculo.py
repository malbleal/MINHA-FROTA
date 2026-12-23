"""Veiculo da frota e seu status operacional."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import StatusVeiculo, enum_type

if TYPE_CHECKING:
    from app.models.documento import Documento
    from app.models.movimentacao import Movimentacao
    from app.models.ocorrencia import Ocorrencia
    from app.models.ordem_manutencao import OrdemManutencao
    from app.models.unidade import Unidade


class Veiculo(Base, TimestampMixin):
    """Veiculo identificado pela placa, com hodometro e status."""

    __tablename__ = "veiculo"

    id: Mapped[int] = mapped_column(primary_key=True)
    unidade_id: Mapped[int | None] = mapped_column(
        ForeignKey("unidade.id", ondelete="SET NULL"), nullable=True, index=True
    )
    placa: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    renavam: Mapped[str | None] = mapped_column(String(11), unique=True, nullable=True)
    marca: Mapped[str] = mapped_column(String(60), nullable=False)
    modelo: Mapped[str] = mapped_column(String(80), nullable=False)
    ano_fabricacao: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ano_modelo: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cor: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tipo: Mapped[str | None] = mapped_column(String(40), nullable=True)
    hodometro_atual: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    status: Mapped[StatusVeiculo] = mapped_column(
        enum_type(StatusVeiculo, "status_veiculo"),
        nullable=False,
        default=StatusVeiculo.DISPONIVEL,
        server_default=StatusVeiculo.DISPONIVEL.value,
    )
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    unidade: Mapped["Unidade | None"] = relationship(back_populates="veiculos")
    movimentacoes: Mapped[list["Movimentacao"]] = relationship(
        back_populates="veiculo"
    )
    ocorrencias: Mapped[list["Ocorrencia"]] = relationship(back_populates="veiculo")
    ordens_manutencao: Mapped[list["OrdemManutencao"]] = relationship(
        back_populates="veiculo"
    )
    documentos: Mapped[list["Documento"]] = relationship(back_populates="veiculo")