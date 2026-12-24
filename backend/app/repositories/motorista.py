"""Acesso a dados do motorista."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.motorista import Motorista


class MotoristaRepositorio:
    """Consultas e escritas da tabela motorista."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, motorista_id: int) -> Motorista | None:
        return self.db.get(Motorista, motorista_id)

    def obter_por_usuario(self, usuario_id: int) -> Motorista | None:
        consulta = select(Motorista).where(Motorista.usuario_id == usuario_id)
        return self.db.execute(consulta).scalar_one_or_none()

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        ativo: bool | None,
        unidade_id: int | None,
        nome: str | None,
        cnh_ate: date | None,
    ) -> Select:
        if ativo is not None:
            consulta = consulta.where(Motorista.ativo.is_(ativo))
        if unidade_id is not None:
            consulta = consulta.where(Motorista.unidade_id == unidade_id)
        if nome:
            consulta = consulta.where(Motorista.nome.ilike(f"%{nome.strip()}%"))
        if cnh_ate is not None:
            consulta = consulta.where(Motorista.cnh_validade <= cnh_ate)
        return consulta

    def listar(
        self,
        *,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        nome: str | None = None,
        cnh_ate: date | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Motorista]:
        consulta = self._aplicar_filtros(
            select(Motorista),
            ativo=ativo,
            unidade_id=unidade_id,
            nome=nome,
            cnh_ate=cnh_ate,
        )
        consulta = consulta.order_by(Motorista.nome).limit(limite).offset(deslocamento)
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        nome: str | None = None,
        cnh_ate: date | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Motorista.id)),
            ativo=ativo,
            unidade_id=unidade_id,
            nome=nome,
            cnh_ate=cnh_ate,
        )
        return int(self.db.execute(consulta).scalar_one())

    def criar(self, dados: dict) -> Motorista:
        motorista = Motorista(**dados)
        self.db.add(motorista)
        self.db.flush()
        return motorista

    def atualizar(self, motorista: Motorista, dados: dict) -> Motorista:
        for campo, valor in dados.items():
            setattr(motorista, campo, valor)
        self.db.flush()
        return motorista

    def existe_cpf(self, cpf: str, ignorar_id: int | None = None) -> bool:
        consulta = select(Motorista.id).where(Motorista.cpf == cpf)
        if ignorar_id is not None:
            consulta = consulta.where(Motorista.id != ignorar_id)
        return self.db.execute(consulta.limit(1)).scalar_one_or_none() is not None

    def existe_usuario(self, usuario_id: int, ignorar_id: int | None = None) -> bool:
        consulta = select(Motorista.id).where(Motorista.usuario_id == usuario_id)
        if ignorar_id is not None:
            consulta = consulta.where(Motorista.id != ignorar_id)
        return self.db.execute(consulta.limit(1)).scalar_one_or_none() is not None