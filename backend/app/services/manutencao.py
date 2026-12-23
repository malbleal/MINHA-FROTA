"""Regras de negocio da ordem de manutencao e dos itens."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.anexo import Anexo
from app.models.enums import (
    CategoriaAnexo,
    StatusOcorrencia,
    StatusOrdemManutencao,
    StatusVeiculo,
)
from app.models.item_manutencao import ItemManutencao
from app.models.ordem_manutencao import OrdemManutencao
from app.repositories.manutencao import (
    STATUS_ORDEM_ABERTOS,
    ItemManutencaoRepositorio,
    OrdemManutencaoRepositorio,
)
from app.repositories.ocorrencia import OcorrenciaRepositorio
from app.repositories.veiculo import VeiculoRepositorio
from app.schemas.manutencao import (
    ItemManutencaoCriar,
    OrdemManutencaoAlterarStatus,
    OrdemManutencaoCriar,
)
from app.services.anexo import AnexoServico, ArquivoEntrada

TRANSICOES = {
    StatusOrdemManutencao.ABERTA: (
        StatusOrdemManutencao.EM_ANDAMENTO,
        StatusOrdemManutencao.CONCLUIDA,
        StatusOrdemManutencao.CANCELADA,
    ),
    StatusOrdemManutencao.EM_ANDAMENTO: (
        StatusOrdemManutencao.CONCLUIDA,
        StatusOrdemManutencao.CANCELADA,
    ),
    StatusOrdemManutencao.CONCLUIDA: (),
    StatusOrdemManutencao.CANCELADA: (),
}

STATUS_QUE_LIBERAM_VEICULO = (
    StatusOrdemManutencao.CONCLUIDA,
    StatusOrdemManutencao.CANCELADA,
)


class ManutencaoServico:
    """Abertura pelo gestor, itens da nota e ciclo de vida da ordem."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ordens = OrdemManutencaoRepositorio(db)
        self.itens = ItemManutencaoRepositorio(db)
        self.veiculos = VeiculoRepositorio(db)
        self.ocorrencias = OcorrenciaRepositorio(db)
        self.anexos = AnexoServico(db)

    def obter(self, ordem_id: int) -> OrdemManutencao:
        ordem = self.ordens.obter(ordem_id)
        if ordem is None:
            raise NaoEncontrado("Ordem de manutencao nao encontrada.")
        return ordem

    def abrir(
        self,
        dados: OrdemManutencaoCriar,
        *,
        usuario_gestor_id: int,
    ) -> OrdemManutencao:
        veiculo = self.veiculos.obter_para_atualizacao(dados.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        if not veiculo.ativo:
            raise RegraNegada("Veiculo inativo nao pode entrar em manutencao.")
        if self.ordens.existe_ordem_aberta(veiculo.id):
            raise Conflito("Veiculo ja possui ordem de manutencao aberta.")
        if veiculo.status == StatusVeiculo.MANUTENCAO:
            raise Conflito("Veiculo ja esta em manutencao.")
        if self.ordens.existe_movimentacao_aberta(veiculo.id):
            raise RegraNegada("Veiculo em uso nao pode entrar em manutencao.")

        if dados.ocorrencia_id is not None:
            ocorrencia = self.ocorrencias.obter(dados.ocorrencia_id)
            if ocorrencia is None:
                raise NaoEncontrado("Ocorrencia nao encontrada.")
            if ocorrencia.veiculo_id != veiculo.id:
                raise RegraNegada("Ocorrencia pertence a outro veiculo.")
            if ocorrencia.status == StatusOcorrencia.CANCELADA:
                raise RegraNegada("Ocorrencia cancelada nao gera ordem.")

        try:
            ordem = self.ordens.criar(
                {
                    "veiculo_id": veiculo.id,
                    "ocorrencia_id": dados.ocorrencia_id,
                    "usuario_gestor_id": usuario_gestor_id,
                    "status": StatusOrdemManutencao.ABERTA,
                    "valor_total": Decimal("0.00"),
                    "observacao": dados.observacao,
                }
            )
            self.veiculos.atualizar(veiculo, {"status": StatusVeiculo.MANUTENCAO})
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return ordem

    def adicionar_item(
        self,
        ordem_id: int,
        dados: ItemManutencaoCriar,
        *,
        usuario_gestor_id: int,
    ) -> ItemManutencao:
        ordem = self._ordem_editavel(ordem_id)
        try:
            item = self.itens.criar(
                {
                    "ordem_manutencao_id": ordem.id,
                    "tipo": dados.tipo,
                    "descricao": dados.descricao,
                    "preco": dados.preco,
                }
            )
            self._recalcular_total(ordem)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return item

    def remover_item(self, ordem_id: int, item_id: int) -> OrdemManutencao:
        ordem = self._ordem_editavel(ordem_id)
        item = self.itens.obter(item_id)
        if item is None or item.ordem_manutencao_id != ordem.id:
            raise NaoEncontrado("Item nao encontrado nesta ordem.")
        try:
            self.itens.remover(item)
            self._recalcular_total(ordem)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return ordem

    def alterar_status(
        self,
        ordem_id: int,
        dados: OrdemManutencaoAlterarStatus,
        *,
        usuario_gestor_id: int,
    ) -> OrdemManutencao:
        ordem = self.ordens.obter_para_atualizacao(ordem_id)
        if ordem is None:
            raise NaoEncontrado("Ordem de manutencao nao encontrada.")
        if dados.status == ordem.status:
            raise Conflito("Ordem ja esta com esse status.")
        if dados.status not in TRANSICOES[ordem.status]:
            raise Conflito(
                f"Transicao nao permitida: {ordem.status.value} "
                f"para {dados.status.value}."
            )

        veiculo = self.veiculos.obter_para_atualizacao(ordem.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        campos: dict = {"status": dados.status}
        if dados.status == StatusOrdemManutencao.CONCLUIDA:
            campos["concluida_em"] = datetime.now(timezone.utc)

        try:
            self.ordens.atualizar(ordem, campos)
            if dados.status in STATUS_QUE_LIBERAM_VEICULO:
                self._liberar_veiculo(veiculo)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return ordem

    def anexar(
        self,
        ordem_id: int,
        arquivos: Sequence[ArquivoEntrada],
        *,
        usuario_id: int,
        referencia: datetime | None = None,
    ) -> list[Anexo]:
        ordem = self.obter(ordem_id)
        if ordem.status == StatusOrdemManutencao.CANCELADA:
            raise Conflito("Ordem cancelada nao recebe anexos.")
        if not arquivos:
            raise RegraNegada("Informe ao menos um arquivo.")

        momento = referencia if referencia is not None else datetime.now(timezone.utc)
        try:
            registrados = [
                self.anexos.registrar(
                    categoria=CategoriaAnexo.MANUTENCAO,
                    arquivo=arquivo,
                    usuario_id=usuario_id,
                    referencia=momento,
                    ordem_manutencao_id=ordem.id,
                )
                for arquivo in arquivos
            ]
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return registrados

    def listar_itens(self, ordem_id: int) -> list[ItemManutencao]:
        self.obter(ordem_id)
        return list(self.itens.listar_por_ordem(ordem_id))

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        ocorrencia_id: int | None = None,
        status: StatusOrdemManutencao | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[OrdemManutencao], int]:
        itens = list(
            self.ordens.listar(
                veiculo_id=veiculo_id,
                ocorrencia_id=ocorrencia_id,
                status=status,
                inicio=inicio,
                fim=fim,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.ordens.contar(
            veiculo_id=veiculo_id,
            ocorrencia_id=ocorrencia_id,
            status=status,
            inicio=inicio,
            fim=fim,
        )
        return itens, total

    def _ordem_editavel(self, ordem_id: int) -> OrdemManutencao:
        ordem = self.ordens.obter_para_atualizacao(ordem_id)
        if ordem is None:
            raise NaoEncontrado("Ordem de manutencao nao encontrada.")
        if ordem.status not in STATUS_ORDEM_ABERTOS:
            raise Conflito(
                f"Ordem {ordem.status.value} nao aceita novos itens."
            )
        return ordem

    def _recalcular_total(self, ordem: OrdemManutencao) -> None:
        total = self.itens.somar_preco(ordem.id)
        self.ordens.atualizar(ordem, {"valor_total": total})

    def _liberar_veiculo(self, veiculo) -> None:
        if not veiculo.ativo:
            return
        if veiculo.status != StatusVeiculo.MANUTENCAO:
            return
        self.veiculos.atualizar(veiculo, {"status": StatusVeiculo.DISPONIVEL})