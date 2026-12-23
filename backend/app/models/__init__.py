"""Modelos SQLAlchemy do Minha Frota."""

from app.models.abastecimento import Abastecimento
from app.models.anexo import Anexo
from app.models.anotacao_movimentacao import AnotacaoMovimentacao
from app.models.base import Base, TimestampMixin
from app.models.configuracao import Configuracao
from app.models.documento import Documento
from app.models.item_manutencao import ItemManutencao
from app.models.motorista import Motorista
from app.models.movimentacao import Movimentacao
from app.models.ocorrencia import Ocorrencia
from app.models.ordem_manutencao import OrdemManutencao
from app.models.unidade import Unidade
from app.models.usuario import Usuario
from app.models.veiculo import Veiculo
from app.models.vistoria import Vistoria

__all__ = [
    "Abastecimento",
    "Anexo",
    "AnotacaoMovimentacao",
    "Base",
    "Configuracao",
    "Documento",
    "ItemManutencao",
    "Motorista",
    "Movimentacao",
    "Ocorrencia",
    "OrdemManutencao",
    "TimestampMixin",
    "Unidade",
    "Usuario",
    "Veiculo",
    "Vistoria",
]