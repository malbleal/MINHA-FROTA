"""Acesso a dados do veiculo."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, desc, func, literal, select, union_all
from sqlalchemy.orm import Session

from app.models.abastecimento import Abastecimento
from app.models.enums import StatusVeiculo
from app.models.leitura_hodometro import LeituraHodometro
from app.models.movimentacao import Movimentacao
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
        placa: str | None,
    ) -> Select:
        if status is not None:
            consulta = consulta.where(Veiculo.status == status)
        if ativo is not None:
            consulta = consulta.where(Veiculo.ativo.is_(ativo))
        if placa:
            consulta = consulta.where(Veiculo.placa == placa)
        return consulta

    def listar(
        self,
        *,
        status: StatusVeiculo | None = None,
        ativo: bool | None = None,
        placa: str | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Veiculo]:
        consulta = self._aplicar_filtros(
            select(Veiculo),
            status=status,
            ativo=ativo,
            placa=placa,
        )
        consulta = consulta.order_by(Veiculo.placa).limit(limite).offset(deslocamento)
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        status: StatusVeiculo | None = None,
        ativo: bool | None = None,
        placa: str | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Veiculo.id)),
            status=status,
            ativo=ativo,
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

    def listar_disponiveis(self) -> Sequence[Veiculo]:
        consulta = select(Veiculo).where(
            Veiculo.ativo.is_(True),
            Veiculo.status == StatusVeiculo.DISPONIVEL,
        )
        consulta = consulta.order_by(Veiculo.placa)
        return self.db.execute(consulta).scalars().all()

    def registrar_leitura(
        self,
        veiculo_id: int,
        hodometro: int,
        origem: str,
        usuario_id: int | None = None,
    ) -> None:
        """Guarda uma leitura de hodometro (cadastro inicial ou ajuste manual)."""
        self.db.add(
            LeituraHodometro(
                veiculo_id=veiculo_id,
                hodometro=hodometro,
                origem=origem,
                usuario_id=usuario_id,
            )
        )
        self.db.flush()

    def leituras_hodometro(
        self, veiculo_id: int, limite: int = 200
    ) -> list[tuple[datetime, str, int, int]]:
        """Consolida as leituras do hodometro: saida, retorno, abastecimento e ajuste.

        Le de movimentacao, abastecimento e leitura_hodometro sem alterar nada;
        a mais recente vem primeiro.
        """
        saidas = select(
            Movimentacao.liberada_em.label("momento"),
            literal("saida").label("origem"),
            Movimentacao.hodometro_saida.label("valor"),
            Movimentacao.id.label("referencia_id"),
        ).where(
            Movimentacao.veiculo_id == veiculo_id,
            Movimentacao.liberada_em.is_not(None),
            Movimentacao.hodometro_saida.is_not(None),
        )
        retornos = select(
            Movimentacao.encerrada_em.label("momento"),
            literal("retorno").label("origem"),
            Movimentacao.hodometro_retorno.label("valor"),
            Movimentacao.id.label("referencia_id"),
        ).where(
            Movimentacao.veiculo_id == veiculo_id,
            Movimentacao.encerrada_em.is_not(None),
            Movimentacao.hodometro_retorno.is_not(None),
        )
        abastecimentos = select(
            Abastecimento.abastecido_em.label("momento"),
            literal("abastecimento").label("origem"),
            Abastecimento.hodometro.label("valor"),
            Abastecimento.id.label("referencia_id"),
        ).where(
            Abastecimento.veiculo_id == veiculo_id,
        )
        ajustes = select(
            LeituraHodometro.registrado_em.label("momento"),
            LeituraHodometro.origem.label("origem"),
            LeituraHodometro.hodometro.label("valor"),
            LeituraHodometro.id.label("referencia_id"),
        ).where(
            LeituraHodometro.veiculo_id == veiculo_id,
        )
        consulta = (
            union_all(saidas, retornos, abastecimentos, ajustes)
            .order_by(desc("momento"))
            .limit(limite)
        )
        return [
            (row.momento, str(row.origem), int(row.valor), int(row.referencia_id))
            for row in self.db.execute(consulta)
        ]