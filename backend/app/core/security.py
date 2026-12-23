"""Regras de identificacao e de validade usadas pelo Minha Frota."""

from __future__ import annotations

import re
import secrets
from datetime import date, timedelta
from enum import Enum

CODIGO_ACESSO_TAMANHO = 8
CODIGO_ACESSO_PADRAO = re.compile(r"^\d{8}$")
DIAS_ALERTA_CNH = 30


class SituacaoCNH(str, Enum):
    """Situacao da CNH em relacao a data de referencia."""

    REGULAR = "regular"
    ALERTA = "alerta"
    VENCIDA = "vencida"


def gerar_codigo_acesso(ano: int | None = None) -> str:
    """Gera um codigo de 8 digitos: ano vigente (4) mais sufixo aleatorio (4)."""
    ano_referencia = ano if ano is not None else date.today().year
    if not 1000 <= ano_referencia <= 9999:
        raise ValueError("Ano fora do intervalo de quatro digitos.")
    sufixo = secrets.randbelow(10_000)
    return f"{ano_referencia}{sufixo:04d}"


def codigo_acesso_valido(codigo: str) -> bool:
    """Confere o formato: exatamente oito digitos."""
    return bool(CODIGO_ACESSO_PADRAO.fullmatch(codigo))


def codigo_acesso_do_ano(codigo: str, ano: int | None = None) -> bool:
    """Confere formato e se os quatro primeiros digitos sao o ano vigente."""
    if not codigo_acesso_valido(codigo):
        return False
    ano_referencia = ano if ano is not None else date.today().year
    return codigo[:4] == str(ano_referencia)


def dias_ate_vencimento(validade: date, referencia: date | None = None) -> int:
    """Dias entre a referencia e a validade. Negativo quando ja venceu."""
    base = referencia if referencia is not None else date.today()
    return (validade - base).days


def situacao_cnh(validade: date, referencia: date | None = None) -> SituacaoCNH:
    """Classifica a CNH em regular, alerta de 30 dias ou vencida."""
    dias = dias_ate_vencimento(validade, referencia)
    if dias < 0:
        return SituacaoCNH.VENCIDA
    if dias <= DIAS_ALERTA_CNH:
        return SituacaoCNH.ALERTA
    return SituacaoCNH.REGULAR


def cnh_bloqueia_saida(validade: date, referencia: date | None = None) -> bool:
    """Bloqueio de saida: apenas CNH vencida impede a liberacao."""
    return situacao_cnh(validade, referencia) is SituacaoCNH.VENCIDA


def limite_alerta_cnh(referencia: date | None = None) -> date:
    """Data limite da janela de alerta, usada em consultas de vencimento."""
    base = referencia if referencia is not None else date.today()
    return base + timedelta(days=DIAS_ALERTA_CNH)