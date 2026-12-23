"""Anexo compartilhado por abastecimento, ocorrencia, documento e manutencao."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import CategoriaAnexo, enum_type

if TYPE_CHECKING:
    from app.models.abastecimento import Abastecimento
    from app.models.documento import Documento
    from app.models.ocorrencia import Ocorrencia
    from app.models.ordem_manutencao import OrdemManutencao
    from app.models.usuario import Usuario


class Anexo(Base):
    """Arquivo com categoria e exatamente um vinculo preenchido."""

    __tablename__ = "anexo"
    __table_args__ = (
        CheckConstraint(
            "(CASE WHEN abastecimento_id IS NULL THEN 0 ELSE 1 END"
            " + CASE WHEN ocorrencia_id IS NULL THEN 0 ELSE 1 END"
            " + CASE WHEN documento_id IS NULL THEN 0 ELSE 1 END"
            " + CASE WHEN ordem_manutencao_id IS NULL THEN 0 ELSE 1 END) = 1",
            name="vinculo_unico",
        ),
        CheckConstraint(
            "(categoria = 'abastecimento' AND abastecimento_id IS NOT NULL)"
            " OR (categoria = 'ocorrencia' AND ocorrencia_id IS NOT NULL)"
            " OR (categoria = 'documento' AND documento_id IS NOT NULL)"
            " OR (categoria = 'manutencao' AND ordem_manutencao_id IS NOT NULL)",
            name="categoria_coerente",
        ),
        Index("ix_anexo_categoria", "categoria"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    categoria: Mapped[CategoriaAnexo] = mapped_column(
        enum_type(CategoriaAnexo, "categoria_anexo"), nullable=False
    )
    abastecimento_id: Mapped[int | None] = mapped_column(
        ForeignKey("abastecimento.id", ondelete="CASCADE"), nullable=True
    )
    ocorrencia_id: Mapped[int | None] = mapped_column(
        ForeignKey("ocorrencia.id", ondelete="CASCADE"), nullable=True
    )
    documento_id: Mapped[int | None] = mapped_column(
        ForeignKey("documento.id", ondelete="CASCADE"), nullable=True
    )
    ordem_manutencao_id: Mapped[int | None] = mapped_column(
        ForeignKey("ordem_manutencao.id", ondelete="CASCADE"), nullable=True
    )
    nome_arquivo: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    nome_original: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    tamanho_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    caminho: Mapped[str] = mapped_column(String(255), nullable=False)
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    abastecimento: Mapped["Abastecimento | None"] = relationship(
        back_populates="anexos"
    )
    ocorrencia: Mapped["Ocorrencia | None"] = relationship(back_populates="anexos")
    documento: Mapped["Documento | None"] = relationship(back_populates="anexos")
    ordem_manutencao: Mapped["OrdemManutencao | None"] = relationship(
        back_populates="anexos"
    )
    usuario: Mapped["Usuario | None"] = relationship(back_populates="anexos")