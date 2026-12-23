"""Schemas da vistoria (5 pontos, com campos condicionais)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field, model_validator

from app.models.enums import FracaoTanque, MomentoVistoria
from app.schemas.base import SchemaEntrada, SchemaSaida


class VistoriaCriar(SchemaEntrada):
    """A movimentacao vem da rota. Registrada na saida e no retorno."""

    momento: MomentoVistoria
    pneus_ok: bool
    luzes_ok: bool
    fluidos_ok: bool
    tem_avarias: bool
    avarias_descricao: str | None = Field(default=None, max_length=100)
    tanque_cheio: bool
    fracao_tanque: FracaoTanque | None = None

    @model_validator(mode="after")
    def validar_condicionais(self) -> "VistoriaCriar":
        if self.tem_avarias:
            if not self.avarias_descricao or not self.avarias_descricao.strip():
                raise ValueError("Descreva as avarias (ate 100 caracteres).")
        elif self.avarias_descricao:
            raise ValueError("Descricao de avarias so vale quando ha avarias.")

        if self.tanque_cheio:
            if self.fracao_tanque is not None:
                raise ValueError("Fracao do tanque so vale quando o tanque nao esta cheio.")
        elif self.fracao_tanque is None:
            raise ValueError("Informe a fracao do tanque.")
        return self


class VistoriaSaida(SchemaSaida):
    id: int
    movimentacao_id: int
    momento: MomentoVistoria
    pneus_ok: bool
    luzes_ok: bool
    fluidos_ok: bool
    tem_avarias: bool
    avarias_descricao: str | None
    tanque_cheio: bool
    fracao_tanque: FracaoTanque | None
    usuario_id: int | None
    criado_em: datetime