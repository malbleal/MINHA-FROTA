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