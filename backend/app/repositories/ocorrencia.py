"""Acesso a dados da ocorrencia."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, func, select, text
from sqlalchemy.orm import Session

from app.models.enums import StatusOcorrencia, TipoOcorrencia
from app.models.ocorrencia import Ocorrencia


class OcorrenciaRepositorio:
    """Consultas e escritas da tabela ocorrencia."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, ocorrencia_id: int) -> Ocorrencia | None:
        return self.db.get(Ocorrencia, ocorrencia_id)

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        veiculo_id: int | None,
        motorista_id: int | None,
        movimentacao_id: int | None,
        tipo: TipoOcorrencia | None,
        status: StatusOcorrencia | None,
        inicio: datetime | None,
        fim: datetime | None,
    ) -> Select:
        if veiculo_id is not None:
            consulta = consulta.where(Ocorrencia.veiculo_id == veiculo_id)
        if motorista_id is not None:
            consulta = consulta.where(Ocorrencia.motorista_id == motorista_id)
        if movimentacao_id is not None:
            consulta = consulta.where(Ocorrencia.movimentacao_id == movimentacao_id)
        if tipo is not None:
            consulta = consulta.where(Ocorrencia.tipo == tipo)
        if status is not None:
            consulta = consulta.where(Ocorrencia.status == status)
        if inicio is not None:
            consulta = consulta.where(Ocorrencia.registrada_em >= inicio)
        if fim is not None:
            consulta = consulta.where(Ocorrencia.registrada_em <= fim)
        return consulta

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        movimentacao_id: int | None = None,
        tipo: TipoOcorrencia | None = None,
        status: StatusOcorrencia | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Ocorrencia]:
        consulta = self._aplicar_filtros(
            select(Ocorrencia),
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            movimentacao_id=movimentacao_id,
            tipo=tipo,
            status=status,
            inicio=inicio,
            fim=fim,
        )
        consulta = (
            consulta.order_by(
                Ocorrencia.registrada_em.desc(),
                Ocorrencia.id.desc(),
            )
            .limit(limite)
            .offset(deslocamento)
        )
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        movimentacao_id: int | None = None,
        tipo: TipoOcorrencia | None = None,
        status: StatusOcorrencia | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Ocorrencia.id)),
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            movimentacao_id=movimentacao_id,
            tipo=tipo,
            status=status,
            inicio=inicio,
            fim=fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def proximo_id(self, ano: int) -> int:
        """Gera o identificador no formato ano vigente + sequencial de 001."""
        self.db.execute(
            text("SELECT pg_advisory_xact_lock(:chave)"),
            {"chave": 771001},
        )
        base = ano * 1000
        consulta = select(func.max(Ocorrencia.id)).where(
            Ocorrencia.id >= base,
            Ocorrencia.id < base + 1000,
        )
        maior = self.db.execute(consulta).scalar_one()
        return base + 1 if maior is None else maior + 1

    def criar(self, dados: dict) -> Ocorrencia:
        ocorrencia = Ocorrencia(**dados)
        self.db.add(ocorrencia)
        self.db.flush()
        return ocorrencia

    def atualizar(self, ocorrencia: Ocorrencia, dados: dict) -> Ocorrencia:
        for campo, valor in dados.items():
            setattr(ocorrencia, campo, valor)
        self.db.flush()
        return ocorrencia