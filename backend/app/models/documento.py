"""Documento do veiculo, com validade e anexos."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import TipoDocumento, enum_type

if TYPE_CHECKING:
    from app.models.anexo import Anexo
    from app.models.veiculo import Veiculo


class Documento(Base, TimestampMixin):
    """Documento do veiculo, como CRLV, seguro ou licenciamento."""

    __tablename__ = "documento"

    id: Mapped[int] = mapped_column(primary_key=True)
    veiculo_id: Mapped[int] = mapped_column(
        ForeignKey("veiculo.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    tipo: Mapped[TipoDocumento] = mapped_column(
        enum_type(TipoDocumento, "tipo_documento"), nullable=False
    )
    numero: Mapped[str | None] = mapped_column(String(60), nullable=True)
    emissao: Mapped[date | None] = mapped_column(Date, nullable=True)
    validade: Mapped[date | None] = mapped_column(Date, nullable=True)
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    veiculo: Mapped["Veiculo"] = relationship(back_populates="documentos")
    anexos: Mapped[list["Anexo"]] = relationship(back_populates="documento")