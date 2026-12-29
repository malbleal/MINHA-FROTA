"""Regras de negocio do abastecimento."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NaoEncontrado, RegraNegada
from app.models.abastecimento import Abastecimento
from app.models.enums import CategoriaAnexo, StatusMovimentacao
from app.models.motorista import Motorista
from app.repositories.abastecimento import AbastecimentoRepositorio
from app.repositories.movimentacao import MovimentacaoRepositorio
from app.repositories.veiculo import VeiculoRepositorio
from app.schemas.abastecimento import AbastecimentoCriar
from app.services.anexo import AnexoServico, ArquivoEntrada

TOLERANCIA_VALOR = Decimal("0.01")


class AbastecimentoServico:
    """Lanca o abastecimento sempre dentro de uma movimentacao em uso."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.abastecimentos = AbastecimentoRepositorio(db)
        self.movimentacoes = MovimentacaoRepositorio(db)
        self.veiculos = VeiculoRepositorio(db)
        self.anexos = AnexoServico(db)

    def obter(self, abastecimento_id: int) -> Abastecimento:
        abastecimento = self.abastecimentos.obter(abastecimento_id)
        if abastecimento is None:
            raise NaoEncontrado("Abastecimento nao encontrado.")
        return abastecimento

    def registrar(
        self,
        dados: AbastecimentoCriar,
        *,
        usuario_id: int,
        anexos: Sequence[ArquivoEntrada],
        referencia: datetime | None = None,
    ) -> Abastecimento:
        motorista = self._motorista_do_usuario(usuario_id)

        movimentacao = self.movimentacoes.aberta_do_motorista(motorista.id)
        if movimentacao is None:
            raise RegraNegada("Abastecimento exige movimentacao em uso.")
        if movimentacao.status != StatusMovimentacao.ATIVO:
            raise RegraNegada(
                "Abastecimento so pode ser lancado com a viagem ativa."
            )

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        if dados.hodometro < veiculo.hodometro_atual:
            raise RegraNegada(
                "Hodometro do abastecimento menor que o hodometro atual do veiculo."
            )
        if (
            movimentacao.hodometro_saida is not None
            and dados.hodometro < movimentacao.hodometro_saida
        ):
            raise RegraNegada(
                "Hodometro do abastecimento menor que o hodometro de saida."
            )
        if not anexos:
            raise RegraNegada("Informe a foto do comprovante de pagamento.")
        self._validar_valor_litro(dados)

        try:
            abastecimento = self.abastecimentos.criar(
                {
                    "movimentacao_id": movimentacao.id,
                    "veiculo_id": veiculo.id,
                    "motorista_id": motorista.id,
                    "litros": dados.litros,
                    "valor_total": dados.valor_total,
                    "valor_litro": dados.valor_litro,
                    "posto": dados.posto,
                    "hodometro": dados.hodometro,
                    "abastecido_em": dados.abastecido_em,
                    "usuario_id": usuario_id,
                }
            )
            self.veiculos.atualizar(veiculo, {"hodometro_atual": dados.hodometro})
            momento = referencia if referencia is not None else dados.abastecido_em
            for arquivo in anexos:
                self.anexos.registrar(
                    categoria=CategoriaAnexo.ABASTECIMENTO,
                    arquivo=arquivo,
                    usuario_id=usuario_id,
                    referencia=momento,
                    abastecimento_id=abastecimento.id,
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return abastecimento

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        movimentacao_id: int | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        usuario_id: int | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Abastecimento], int]:
        # Solicitante so ve os proprios registros: filtra pelo motorista vinculado.
        if usuario_id is not None:
            consulta = select(Motorista).where(Motorista.usuario_id == usuario_id)
            vinculado = self.db.execute(consulta).scalar_one_or_none()
            motorista_id = vinculado.id if vinculado is not None else -1
        itens = list(
            self.abastecimentos.listar(
                veiculo_id=veiculo_id,
                motorista_id=motorista_id,
                movimentacao_id=movimentacao_id,
                inicio=inicio,
                fim=fim,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.abastecimentos.contar(
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            movimentacao_id=movimentacao_id,
            inicio=inicio,
            fim=fim,
        )
        return itens, total

    def _motorista_do_usuario(self, usuario_id: int) -> Motorista:
        consulta = select(Motorista).where(Motorista.usuario_id == usuario_id)
        motorista = self.db.execute(consulta).scalar_one_or_none()
        if motorista is None:
            raise NaoEncontrado("Usuario sem motorista vinculado.")
        if not motorista.ativo:
            raise RegraNegada("Motorista inativo nao pode registrar abastecimento.")
        return motorista

    def _validar_valor_litro(self, dados: AbastecimentoCriar) -> None:
        if dados.valor_litro is None:
            return
        esperado = (dados.litros * dados.valor_litro).quantize(TOLERANCIA_VALOR)
        if abs(esperado - dados.valor_total) > TOLERANCIA_VALOR:
            raise RegraNegada("Valor do litro nao fecha com o total.")