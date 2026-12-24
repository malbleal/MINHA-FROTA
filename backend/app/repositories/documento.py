"""Acesso a dados do documento do veiculo."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.documento import Documento
from app.models.enums import TipoDocumento


class DocumentoRepositorio:
    """Consultas e escritas da tabela documento."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, documento_id: int) -> Documento | None:
        return self.db.get(Documento, documento_id)

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        veiculo_id: int | None,
        tipo: TipoDocumento | None,
        ativo: bool | None,
        validade_ate: date | None,
    ) -> Select:
        if veiculo_id is not None:
            consulta = consulta.where(Documento.veiculo_id == veiculo_id)
        if tipo is not None:
            consulta = consulta.where(Documento.tipo == tipo)
        if ativo is not None:
            consulta = consulta.where(Documento.ativo.is_(ativo))
        if validade_ate is not None:
            consulta = consulta.where(Documento.validade.is_not(None))
            consulta = consulta.where(Documento.validade <= validade_ate)
        return consulta

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        tipo: TipoDocumento | None = None,
        ativo: bool | None = None,
        validade_ate: date | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Documento]:
        consulta = self._aplicar_filtros(
            select(Documento),
            veiculo_id=veiculo_id,
            tipo=tipo,
            ativo=ativo,
            validade_ate=validade_ate,
        )
        consulta = (
            consulta.order_by(Documento.validade.nulls_last(), Documento.id)
            .limit(limite)
            .offset(deslocamento)
        )
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        veiculo_id: int | None = None,
        tipo: TipoDocumento | None = None,
        ativo: bool | None = None,
        validade_ate: date | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Documento.id)),
            veiculo_id=veiculo_id,
            tipo=tipo,
            ativo=ativo,
            validade_ate=validade_ate,
        )
        return int(self.db.execute(consulta).scalar_one())

    def criar(self, dados: dict) -> Documento:
        documento = Documento(**dados)
        self.db.add(documento)
        self.db.flush()
        return documento

    def atualizar(self, documento: Documento, dados: dict) -> Documento:
        for campo, valor in dados.items():
            setattr(documento, campo, valor)
        self.db.flush()
        return documento