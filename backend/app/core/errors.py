"""Erros de dominio do Minha Frota, independentes de HTTP."""
from __future__ import annotations


class ErroDominio(Exception):
    """Base dos erros de regra de negocio."""

    status_http: int = 400

    def __init__(self, detalhe: str) -> None:
        super().__init__(detalhe)
        self.detalhe = detalhe


class NaoEncontrado(ErroDominio):
    """Registro inexistente."""

    status_http = 404


class Conflito(ErroDominio):
    """Estado atual ou unicidade em conflito."""

    status_http = 409


class RegraNegada(ErroDominio):
    """Regra de negocio impede a operacao."""

    status_http = 422


class NaoAutenticado(ErroDominio):
    """Codigo de acesso ausente, invalido ou de usuario inativo."""

    status_http = 401


class SemPermissao(ErroDominio):
    """Perfil sem direito a operacao."""

    status_http = 403