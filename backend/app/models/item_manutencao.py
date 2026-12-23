"""Item da ordem de manutencao: peca ou mao de obra."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import TipoItemManutencao, enum_type

if TYPE_CHECKING:
    from app.models.ordem_manutencao import OrdemManutencao


class ItemManutencao(Base):
    """Linha da nota: tipo peca (padrao) ou mao de obra, com preco."""

    __tablename__ = "item_manutencao"
    __table_args__ = (
        CheckConstraint("preco >= 0", name="preco_nao_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ordem_manutencao_id: Mapped[int] = mapped_column(
        ForeignKey("ordem_manutencao.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tipo: Mapped[TipoItemManutencao] = mapped_column(
        enum_type(TipoItemManutencao, "tipo_item_manutencao"),
        nullable=False,
        default=TipoItemManutencao.PECA,
        server_default=TipoItemManutencao.PECA.value,
    )
    descricao: Mapped[str] = mapped_column(String(160), nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    ordem_manutencao: Mapped["OrdemManutencao"] = relationship(back_populates="itens")