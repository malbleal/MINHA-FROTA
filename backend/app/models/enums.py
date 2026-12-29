"""Enumeracoes do dominio do Minha Frota."""

import enum

from sqlalchemy import Enum as SAEnum


class PerfilUsuario(str, enum.Enum):
    ADMINISTRADOR = "administrador"
    GESTOR = "gestor"
    PORTARIA = "portaria"
    SOLICITANTE = "solicitante"


class StatusVeiculo(str, enum.Enum):
    DISPONIVEL = "disponivel"
    RESERVADO = "reservado"
    EM_USO = "em_uso"
    MANUTENCAO = "manutencao"
    INATIVO = "inativo"


class StatusMovimentacao(str, enum.Enum):
    PENDENTE = "pendente"
    APROVADA = "aprovada"
    ATIVO = "ativo"
    AGUARDANDO_ENTREGA = "aguardando_entrega"
    ENTREGUE = "entregue"
    RECUSADA = "recusada"
    CANCELADA = "cancelada"


class MomentoVistoria(str, enum.Enum):
    SAIDA = "saida"
    RETORNO = "retorno"


class FracaoTanque(str, enum.Enum):
    TRES_QUARTOS = "3_4"
    MEIO = "1_2"
    UM_QUARTO = "1_4"
    RESERVA = "reserva"


class TipoItemManutencao(str, enum.Enum):
    PECA = "peca"
    MAO_DE_OBRA = "mao_de_obra"


class CategoriaAnexo(str, enum.Enum):
    ABASTECIMENTO = "abastecimento"
    OCORRENCIA = "ocorrencia"
    DOCUMENTO = "documento"
    MANUTENCAO = "manutencao"


class StatusOrdemManutencao(str, enum.Enum):
    ABERTA = "aberta"
    EM_ANDAMENTO = "em_andamento"
    CONCLUIDA = "concluida"
    CANCELADA = "cancelada"


class TipoOcorrencia(str, enum.Enum):
    ARRANHAO = "arranhao"
    BATIDA_LEVE = "batida_leve"
    BATIDA_GRAVE = "batida_grave"
    OUTRO = "outro"


class StatusOcorrencia(str, enum.Enum):
    ABERTA = "aberta"
    EM_ANALISE = "em_analise"
    RESOLVIDA = "resolvida"
    CANCELADA = "cancelada"


class TipoDocumento(str, enum.Enum):
    CRLV = "crlv"
    SEGURO = "seguro"
    IPVA = "ipva"
    LICENCIAMENTO = "licenciamento"
    OUTRO = "outro"


def enum_type(enum_cls: type[enum.Enum], nome: str) -> SAEnum:
    """Monta a coluna de enum gravada como VARCHAR com CHECK constraint."""
    return SAEnum(
        enum_cls,
        name=nome,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda cls: [membro.value for membro in cls],
        length=30,
    )