"""Regras de negocio do cadastro de veiculo."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.enums import StatusVeiculo
from app.models.unidade import Unidade
from app.models.veiculo import Veiculo
from app.repositories.movimentacao import MovimentacaoRepositorio
from app.repositories.veiculo import VeiculoRepositorio
from app.schemas.veiculo import VeiculoAtualizar, VeiculoCriar


class VeiculoServico:
    """Orquestra as regras do veiculo sobre o repositorio."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.veiculos = VeiculoRepositorio(db)
        self.movimentacoes = MovimentacaoRepositorio(db)

    def obter(self, veiculo_id: int) -> Veiculo:
        veiculo = self.veiculos.obter(veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        return veiculo

    def criar(self, dados: VeiculoCriar) -> Veiculo:
        valores = dados.model_dump()
        self._validar_unidade(valores.get("unidade_id"))
        if self.veiculos.existe_placa(valores["placa"]):
            raise Conflito(f"Placa ja cadastrada: {valores['placa']}.")
        renavam = valores.get("renavam")
        if renavam and self.veiculos.existe_renavam(renavam):
            raise Conflito(f"Renavam ja cadastrado: {renavam}.")
        veiculo = self.veiculos.criar(valores)
        self.db.commit()
        return veiculo

    def atualizar(self, veiculo_id: int, dados: VeiculoAtualizar) -> Veiculo:
        veiculo = self.obter(veiculo_id)
        valores = dados.model_dump(exclude_unset=True)

        if "unidade_id" in valores:
            self._validar_unidade(valores["unidade_id"])

        if "placa" in valores and self.veiculos.existe_placa(
            valores["placa"], ignorar_id=veiculo.id
        ):
            raise Conflito(f"Placa ja cadastrada: {valores['placa']}.")

        renavam = valores.get("renavam")
        if renavam and self.veiculos.existe_renavam(renavam, ignorar_id=veiculo.id):
            raise Conflito(f"Renavam ja cadastrado: {renavam}.")

        novo_hodometro = valores.get("hodometro_atual")
        if novo_hodometro is not None and novo_hodometro < veiculo.hodometro_atual:
            raise RegraNegada("Hodometro nao pode retroceder.")

        self.veiculos.atualizar(veiculo, valores)
        self.db.commit()
        return veiculo

    def inativar(self, veiculo_id: int) -> Veiculo:
        veiculo = self.obter(veiculo_id)
        if not veiculo.ativo:
            return veiculo
        if self.movimentacoes.aberta_do_veiculo(veiculo.id) is not None:
            raise Conflito("Veiculo com movimentacao aberta nao pode ser inativado.")
        self.veiculos.atualizar(
            veiculo,
            {"ativo": False, "status": StatusVeiculo.INATIVO},
        )
        self.db.commit()
        return veiculo

    def listar(
        self,
        *,
        status: StatusVeiculo | None = None,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        placa: str | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Veiculo], int]:
        itens = list(
            self.veiculos.listar(
                status=status,
                ativo=ativo,
                unidade_id=unidade_id,
                placa=placa,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.veiculos.contar(
            status=status,
            ativo=ativo,
            unidade_id=unidade_id,
            placa=placa,
        )
        return itens, total

    def listar_disponiveis(self, unidade_id: int | None = None) -> list[Veiculo]:
        return list(self.veiculos.listar_disponiveis(unidade_id))

    def _validar_unidade(self, unidade_id: int | None) -> None:
        if unidade_id is None:
            return
        if self.db.get(Unidade, unidade_id) is None:
            raise NaoEncontrado("Unidade nao encontrada.")