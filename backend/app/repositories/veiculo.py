"""Acesso a dados do veiculo."""
from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.enums import StatusVeiculo
from app.models.veiculo import Veiculo


class VeiculoRepositorio:
    """Consultas e escritas da tabela veiculo."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, veiculo_id: int) -> Veiculo | None:
        return self.db.get(Veiculo, veiculo_id)

    def obter_para_atualizacao(self, veiculo_id: int) -> Veiculo | None:
        """Trava a linha do veiculo ate o fim da transacao."""
        consulta = select(Veiculo).where(Veiculo.id == veiculo_id).with_for_update()
        return self.db.execute(consulta).scalar_one_or_none()

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        status: StatusVeiculo | None,
        ativo: bool | None,
        unidade_id: int | None,
        placa: str | None,
    ) -> Select:
        if status is not None:
            consulta = consulta.where(Veiculo.status == status)
        if ativo is not None:
            consulta = consulta.where(Veiculo.ativo.is_(ativo))
        if unidade_id is not None:
            consulta = consulta.where(Veiculo.unidade_id == unidade_id)
        if placa:
            consulta = consulta.where(Veiculo.placa == placa)
        return consulta

    def listar(
        self,
        *,
        status: StatusVeiculo | None = None,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        placa: str | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Veiculo]:
        consulta = self._aplicar_filtros(
            select(Veiculo),
            status=status,
            ativo=ativo,
            unidade_id=unidade_id,
            placa=placa,
        )
        consulta = consulta.order_by(Veiculo.placa).limit(limite).offset(deslocamento)
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        status: StatusVeiculo | None = None,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        placa: str | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Veiculo.id)),
            status=status,
            ativo=ativo,
            unidade_id=unidade_id,
            placa=placa,
        )
        return int(self.db.execute(consulta).scalar_one())

    def criar(self, dados: dict) -> Veiculo:
        veiculo = Veiculo(**dados)
        self.db.add(veiculo)
        self.db.flush()
        return veiculo

    def atualizar(self, veiculo: Veiculo, dados: dict) -> Veiculo:
        for campo, valor in dados.items():
            setattr(veiculo, campo, valor)
        self.db.flush()
        return veiculo

    def existe_placa(self, placa: str, ignorar_id: int | None = None) -> bool:
        consulta = select(Veiculo.id).where(Veiculo.placa == placa)
        if ignorar_id is not None:
            consulta = consulta.where(Veiculo.id != ignorar_id)
        return self.db.execute(consulta.limit(1)).scalar_one_or_none() is not None

    def existe_renavam(self, renavam: str, ignorar_id: int | None = None) -> bool:
        consulta = select(Veiculo.id).where(Veiculo.renavam == renavam)
        if ignorar_id is not None:
            consulta = consulta.where(Veiculo.id != ignorar_id)
        return self.db.execute(consulta.limit(1)).scalar_one_or_none() is not None

    def listar_disponiveis(self, unidade_id: int | None = None) -> Sequence[Veiculo]:
        consulta = select(Veiculo).where(
            Veiculo.ativo.is_(True),
            Veiculo.status == StatusVeiculo.DISPONIVEL,
        )
        if unidade_id is not None:
            consulta = consulta.where(Veiculo.unidade_id == unidade_id)
        consulta = consulta.order_by(Veiculo.placa)
        return self.db.execute(consulta).scalars().all()