"""Acesso a dados da movimentacao e das anotacoes da portaria."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.anotacao_movimentacao import AnotacaoMovimentacao
from app.models.enums import StatusMovimentacao
from app.models.movimentacao import Movimentacao

STATUS_ABERTOS = (
    StatusMovimentacao.PENDENTE,
    StatusMovimentacao.APROVADA,
    StatusMovimentacao.ATIVO,
    StatusMovimentacao.AGUARDANDO_ENTREGA,
)


class MovimentacaoRepositorio:
    """Consultas e escritas da tabela movimentacao."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, movimentacao_id: int) -> Movimentacao | None:
        return self.db.get(Movimentacao, movimentacao_id)

    def obter_para_atualizacao(self, movimentacao_id: int) -> Movimentacao | None:
        """Trava a linha da movimentacao ate o fim da transacao."""
        consulta = (
            select(Movimentacao)
            .where(Movimentacao.id == movimentacao_id)
            .with_for_update()
        )
        return self.db.execute(consulta).scalar_one_or_none()

    def aberta_do_veiculo(self, veiculo_id: int) -> Movimentacao | None:
        consulta = (
            select(Movimentacao)
            .where(
                Movimentacao.veiculo_id == veiculo_id,
                Movimentacao.status.in_(STATUS_ABERTOS),
            )
            .order_by(Movimentacao.id.desc())
            .limit(1)
        )
        return self.db.execute(consulta).scalar_one_or_none()

    def aberta_do_motorista(self, motorista_id: int) -> Movimentacao | None:
        consulta = (
            select(Movimentacao)
            .where(
                Movimentacao.motorista_id == motorista_id,
                Movimentacao.status.in_(STATUS_ABERTOS),
            )
            .order_by(Movimentacao.id.desc())
            .limit(1)
        )
        return self.db.execute(consulta).scalar_one_or_none()

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        veiculo_id: int | None,
        motorista_id: int | None,
        usuario_solicitante_id: int | None,
        status: StatusMovimentacao | None,
        somente_abertas: bool,
        atrasada: bool | None,
        inicio: datetime | None,
        fim: datetime | None,
    ) -> Select:
        if veiculo_id is not None:
            consulta = consulta.where(Movimentacao.veiculo_id == veiculo_id)
        if motorista_id is not None:
            consulta = consulta.where(Movimentacao.motorista_id == motorista_id)
        if usuario_solicitante_id is not None:
            consulta = consulta.where(
                Movimentacao.usuario_solicitante_id == usuario_solicitante_id
            )
        if status is not None:
            consulta = consulta.where(Movimentacao.status == status)
        if somente_abertas:
            consulta = consulta.where(Movimentacao.status.in_(STATUS_ABERTOS))
        if atrasada is not None:
            consulta = consulta.where(Movimentacao.atrasada.is_(atrasada))
        if inicio is not None:
            consulta = consulta.where(Movimentacao.solicitada_em >= inicio)
        if fim is not None:
            consulta = consulta.where(Movimentacao.solicitada_em <= fim)
        return consulta

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        usuario_solicitante_id: int | None = None,
        status: StatusMovimentacao | None = None,
        somente_abertas: bool = False,
        atrasada: bool | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Movimentacao]:
        consulta = self._aplicar_filtros(
            select(Movimentacao),
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            usuario_solicitante_id=usuario_solicitante_id,
            status=status,
            somente_abertas=somente_abertas,
            atrasada=atrasada,
            inicio=inicio,
            fim=fim,
        )
        consulta = (
            consulta.order_by(
                Movimentacao.solicitada_em.desc(),
                Movimentacao.id.desc(),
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
        usuario_solicitante_id: int | None = None,
        status: StatusMovimentacao | None = None,
        somente_abertas: bool = False,
        atrasada: bool | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Movimentacao.id)),
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            usuario_solicitante_id=usuario_solicitante_id,
            status=status,
            somente_abertas=somente_abertas,
            atrasada=atrasada,
            inicio=inicio,
            fim=fim,
        )
        return int(self.db.execute(consulta).scalar_one())

    def criar(self, dados: dict) -> Movimentacao:
        movimentacao = Movimentacao(**dados)
        self.db.add(movimentacao)
        self.db.flush()
        return movimentacao

    def atualizar(self, movimentacao: Movimentacao, dados: dict) -> Movimentacao:
        for campo, valor in dados.items():
            setattr(movimentacao, campo, valor)
        self.db.flush()
        return movimentacao

    def anotar(
        self,
        *,
        movimentacao_id: int,
        usuario_id: int,
        texto: str,
    ) -> AnotacaoMovimentacao:
        anotacao = AnotacaoMovimentacao(
            movimentacao_id=movimentacao_id,
            usuario_id=usuario_id,
            texto=texto,
        )
        self.db.add(anotacao)
        self.db.flush()
        return anotacao

    def listar_anotacoes(self, movimentacao_id: int) -> Sequence[AnotacaoMovimentacao]:
        consulta = (
            select(AnotacaoMovimentacao)
            .where(AnotacaoMovimentacao.movimentacao_id == movimentacao_id)
            .order_by(AnotacaoMovimentacao.id)
        )
        return self.db.execute(consulta).scalars().all()

    def listar_abertas_ate(self, limite: datetime) -> Sequence[Movimentacao]:
        """Movimentacoes abertas e ainda nao marcadas como atrasadas."""
        consulta = (
            select(Movimentacao)
            .where(
                Movimentacao.status.in_(STATUS_ABERTOS),
                Movimentacao.atrasada.is_(False),
                Movimentacao.solicitada_em <= limite,
            )
            .order_by(Movimentacao.id)
        )
        return self.db.execute(consulta).scalars().all()