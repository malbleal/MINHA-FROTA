"""Regras de montagem dos indicadores do painel."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.core.security import limite_alerta_cnh
from app.models.enums import (
    StatusMovimentacao,
    StatusOcorrencia,
    StatusOrdemManutencao,
    StatusVeiculo,
)
from app.repositories.painel import PainelRepositorio
from app.schemas.documento import DocumentoSaida
from app.schemas.motorista import MotoristaSaida
from app.schemas.movimentacao import MovimentacaoSaida
from app.schemas.painel import (
    PainelIndicadores,
    PainelSaida,
    PainelTotais,
    TotaisMovimentacao,
    TotaisOcorrencia,
    TotaisOrdem,
    TotaisVeiculo,
)


def _janela_do_dia(referencia: date) -> tuple[datetime, datetime]:
    inicio = datetime.combine(referencia, time.min)
    return inicio, inicio + timedelta(days=1)


def _janela_do_mes(referencia: date) -> tuple[datetime, datetime]:
    inicio = datetime.combine(referencia.replace(day=1), time.min)
    if inicio.month == 12:
        fim = inicio.replace(year=inicio.year + 1, month=1)
    else:
        fim = inicio.replace(month=inicio.month + 1)
    return inicio, fim


class PainelServico:
    """Le os agregados do repositorio e monta os contratos de saida."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.painel = PainelRepositorio(db)

    def indicadores(self, referencia: date | None = None) -> PainelIndicadores:
        hoje = referencia or date.today()
        inicio_dia, fim_dia = _janela_do_dia(hoje)
        inicio_mes, fim_mes = _janela_do_mes(hoje)

        return PainelIndicadores(
            veiculos_ativos=self.painel.contar_veiculos_ativos(),
            veiculos_disponiveis=self.painel.contar_veiculos_por_status(
                StatusVeiculo.DISPONIVEL
            ),
            veiculos_reservados=self.painel.contar_veiculos_por_status(
                StatusVeiculo.RESERVADO
            ),
            veiculos_em_uso=self.painel.contar_veiculos_por_status(
                StatusVeiculo.EM_USO
            ),
            veiculos_em_manutencao=self.painel.contar_veiculos_por_status(
                StatusVeiculo.MANUTENCAO
            ),
            saidas_hoje=self.painel.contar_saidas(inicio_dia, fim_dia),
            retornos_hoje=self.painel.contar_retornos(inicio_dia, fim_dia),
            retornos_atrasados=self.painel.contar_retornos_atrasados(),
            combustivel_no_mes=self.painel.somar_combustivel(inicio_mes, fim_mes),
            manutencao_concluida_no_mes=self.painel.somar_manutencao_concluida(
                inicio_mes, fim_mes
            ),
            ordens_em_andamento=self.painel.contar_ordens_em_andamento(),
            ocorrencias_abertas=self.painel.contar_ocorrencias_em_aberto(),
        )

    def resumo(
        self,
        referencia: date | None = None,
        recentes: int = 10,
    ) -> PainelSaida:
        hoje = referencia or date.today()
        limite = limite_alerta_cnh(hoje)

        return PainelSaida(
            atualizado_em=datetime.now(),
            indicadores=self.indicadores(hoje),
            alertas_cnh=[
                MotoristaSaida.model_validate(motorista)
                for motorista in self.painel.motoristas_cnh_a_vencer(limite)
            ],
            alertas_documentos=[
                DocumentoSaida.model_validate(documento)
                for documento in self.painel.documentos_a_vencer(limite)
            ],
            movimentacoes_recentes=[
                MovimentacaoSaida.model_validate(movimentacao)
                for movimentacao in self.painel.movimentacoes_recentes(recentes)
            ],
        )

    def totais(self, referencia: date | None = None) -> PainelTotais:
        veiculos = self.painel.totais_veiculos()
        movimentacoes = self.painel.totais_movimentacoes()
        ordens = self.painel.totais_ordens()
        ocorrencias = self.painel.totais_ocorrencias()

        return PainelTotais(
            atualizado_em=datetime.now(),
            veiculos=TotaisVeiculo(
                disponivel=veiculos.get(StatusVeiculo.DISPONIVEL.value, 0),
                reservado=veiculos.get(StatusVeiculo.RESERVADO.value, 0),
                em_uso=veiculos.get(StatusVeiculo.EM_USO.value, 0),
                manutencao=veiculos.get(StatusVeiculo.MANUTENCAO.value, 0),
                inativo=veiculos.get(StatusVeiculo.INATIVO.value, 0),
                total=sum(veiculos.values()),
            ),
            movimentacoes=TotaisMovimentacao(
                pendente=movimentacoes.get(StatusMovimentacao.PENDENTE.value, 0),
                aprovada=movimentacoes.get(StatusMovimentacao.APROVADA.value, 0),
                ativo=movimentacoes.get(StatusMovimentacao.ATIVO.value, 0),
                aguardando_entrega=movimentacoes.get(
                    StatusMovimentacao.AGUARDANDO_ENTREGA.value, 0
                ),
                entregue=movimentacoes.get(StatusMovimentacao.ENTREGUE.value, 0),
                cancelada=movimentacoes.get(StatusMovimentacao.CANCELADA.value, 0),
                total=sum(movimentacoes.values()),
            ),
            ordens_manutencao=TotaisOrdem(
                aberta=ordens.get(StatusOrdemManutencao.ABERTA.value, 0),
                em_andamento=ordens.get(StatusOrdemManutencao.EM_ANDAMENTO.value, 0),
                concluida=ordens.get(StatusOrdemManutencao.CONCLUIDA.value, 0),
                cancelada=ordens.get(StatusOrdemManutencao.CANCELADA.value, 0),
                total=sum(ordens.values()),
            ),
            ocorrencias=TotaisOcorrencia(
                aberta=ocorrencias.get(StatusOcorrencia.ABERTA.value, 0),
                em_analise=ocorrencias.get(StatusOcorrencia.EM_ANALISE.value, 0),
                resolvida=ocorrencias.get(StatusOcorrencia.RESOLVIDA.value, 0),
                cancelada=ocorrencias.get(StatusOcorrencia.CANCELADA.value, 0),
                total=sum(ocorrencias.values()),
            ),
        )