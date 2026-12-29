"""Contratos de saida dos indicadores do painel.

Contagens e valores sao produzidos pelo servico.
Reservados aparecem separadamente, conforme o dominio do Minha Frota.
Nao inclui indicador de preventiva sem dados de agendamento no modelo.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import SchemaSaida
from app.schemas.documento import DocumentoSaida
from app.schemas.motorista import MotoristaSaida
from app.schemas.movimentacao import MovimentacaoSaida


class PainelIndicadores(SchemaSaida):
    veiculos_ativos: int = Field(ge=0)
    veiculos_disponiveis: int = Field(ge=0)
    veiculos_reservados: int = Field(ge=0)
    veiculos_em_uso: int = Field(ge=0)
    veiculos_em_manutencao: int = Field(ge=0)

    saidas_hoje: int = Field(ge=0)
    retornos_hoje: int = Field(ge=0)
    retornos_atrasados: int = Field(ge=0)

    combustivel_no_mes: Decimal = Field(ge=0)
    manutencao_concluida_no_mes: Decimal = Field(ge=0)

    ordens_em_andamento: int = Field(ge=0)
    ocorrencias_abertas: int = Field(ge=0)


class PainelSaida(SchemaSaida):
    atualizado_em: datetime
    indicadores: PainelIndicadores

    alertas_cnh: list[MotoristaSaida]
    alertas_documentos: list[DocumentoSaida]
    movimentacoes_recentes: list[MovimentacaoSaida]


class TotaisVeiculo(SchemaSaida):
    disponivel: int = Field(ge=0)
    reservado: int = Field(ge=0)
    em_uso: int = Field(ge=0)
    manutencao: int = Field(ge=0)
    inativo: int = Field(ge=0)
    total: int = Field(ge=0)


class TotaisMovimentacao(SchemaSaida):
    pendente: int = Field(ge=0)
    aprovada: int = Field(ge=0)
    ativo: int = Field(ge=0)
    aguardando_entrega: int = Field(ge=0)
    entregue: int = Field(ge=0)
    cancelada: int = Field(ge=0)
    total: int = Field(ge=0)


class TotaisOrdem(SchemaSaida):
    aberta: int = Field(ge=0)
    em_andamento: int = Field(ge=0)
    concluida: int = Field(ge=0)
    cancelada: int = Field(ge=0)
    total: int = Field(ge=0)


class TotaisOcorrencia(SchemaSaida):
    aberta: int = Field(ge=0)
    em_analise: int = Field(ge=0)
    resolvida: int = Field(ge=0)
    cancelada: int = Field(ge=0)
    total: int = Field(ge=0)


class PainelTotais(SchemaSaida):
    atualizado_em: datetime
    veiculos: TotaisVeiculo
    movimentacoes: TotaisMovimentacao
    ordens_manutencao: TotaisOrdem
    ocorrencias: TotaisOcorrencia