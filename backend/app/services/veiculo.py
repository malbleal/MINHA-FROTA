"""Regras de negocio do cadastro de veiculo."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.enums import StatusVeiculo
from app.models.veiculo import Veiculo
from app.repositories.movimentacao import MovimentacaoRepositorio
from app.repositories.veiculo import VeiculoRepositorio
from app.schemas.veiculo import (
    HodometroHistorico,
    HodometroLeitura,
    VeiculoAtualizar,
    VeiculoCriar,
)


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

    def hodometro(self, veiculo_id: int) -> HodometroHistorico:
        """Historico do hodometro do veiculo, do mais recente ao mais antigo."""
        veiculo = self.obter(veiculo_id)
        leituras = [
            HodometroLeitura(
                momento=momento,
                origem=origem,
                valor=valor,
                referencia_id=referencia_id,
            )
            for momento, origem, valor, referencia_id in (
                self.veiculos.leituras_hodometro(veiculo.id)
            )
        ]
        return HodometroHistorico(
            veiculo_id=veiculo.id,
            placa=veiculo.placa,
            modelo=veiculo.modelo,
            hodometro_atual=veiculo.hodometro_atual,
            leituras=leituras,
        )

    def criar(self, dados: VeiculoCriar, usuario_id: int | None = None) -> Veiculo:
        valores = dados.model_dump()
        if self.veiculos.existe_placa(valores["placa"]):
            raise Conflito(f"Placa ja cadastrada: {valores['placa']}.")
        renavam = valores.get("renavam")
        if renavam and self.veiculos.existe_renavam(renavam):
            raise Conflito(f"Renavam ja cadastrado: {renavam}.")
        veiculo = self.veiculos.criar(valores)
        self.veiculos.registrar_leitura(
            veiculo.id, veiculo.hodometro_atual, "cadastro", usuario_id
        )
        self.db.commit()
        return veiculo

    def atualizar(
        self, veiculo_id: int, dados: VeiculoAtualizar, usuario_id: int | None = None
    ) -> Veiculo:
        veiculo = self.obter(veiculo_id)
        valores = dados.model_dump(exclude_unset=True)

        if "placa" in valores and self.veiculos.existe_placa(
            valores["placa"], ignorar_id=veiculo.id
        ):
            raise Conflito(f"Placa ja cadastrada: {valores['placa']}.")

        renavam = valores.get("renavam")
        if renavam and self.veiculos.existe_renavam(renavam, ignorar_id=veiculo.id):
            raise Conflito(f"Renavam ja cadastrado: {renavam}.")

        anterior = veiculo.hodometro_atual
        novo_hodometro = valores.get("hodometro_atual")
        if novo_hodometro is not None and novo_hodometro < anterior:
            raise RegraNegada("Hodometro nao pode retroceder.")

        self.veiculos.atualizar(veiculo, valores)

        if novo_hodometro is not None and novo_hodometro != anterior:
            self.veiculos.registrar_leitura(
                veiculo.id, novo_hodometro, "ajuste", usuario_id
            )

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
        placa: str | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Veiculo], int]:
        itens = list(
            self.veiculos.listar(
                status=status,
                ativo=ativo,
                placa=placa,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.veiculos.contar(
            status=status,
            ativo=ativo,
            placa=placa,
        )
        return itens, total

    def listar_disponiveis(self) -> list[Veiculo]:
        return list(self.veiculos.listar_disponiveis())