"""Usuario do sistema, identificado por codigo de acesso."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import PerfilUsuario, enum_type

if TYPE_CHECKING:
    from app.models.anexo import Anexo
    from app.models.anotacao_movimentacao import AnotacaoMovimentacao
    from app.models.motorista import Motorista
    from app.models.movimentacao import Movimentacao
    from app.models.unidade import Unidade


class Usuario(Base, TimestampMixin):
    """Usuario com perfil e codigo de acesso fixo de oito digitos."""

    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    unidade_id: Mapped[int | None] = mapped_column(
        ForeignKey("unidade.id", ondelete="SET NULL"), nullable=True, index=True
    )
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    perfil: Mapped[PerfilUsuario] = mapped_column(
        enum_type(PerfilUsuario, "perfil_usuario"), nullable=False
    )
    codigo_acesso: Mapped[str] = mapped_column(String(8), unique=True, nullable=False)
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    criado_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), nullable=True
    )

    unidade: Mapped["Unidade | None"] = relationship(back_populates="usuarios")
    criado_por: Mapped["Usuario | None"] = relationship(remote_side=[id])
    motorista: Mapped["Motorista | None"] = relationship(back_populates="usuario")
    movimentacoes_solicitadas: Mapped[list["Movimentacao"]] = relationship(
        back_populates="usuario_solicitante",
        foreign_keys="Movimentacao.usuario_solicitante_id",
    )
    movimentacoes_liberadas: Mapped[list["Movimentacao"]] = relationship(
        back_populates="usuario_portaria",
        foreign_keys="Movimentacao.usuario_portaria_id",
    )
    anotacoes: Mapped[list["AnotacaoMovimentacao"]] = relationship(
        back_populates="usuario"
    )
    anexos: Mapped[list["Anexo"]] = relationship(back_populates="usuario")