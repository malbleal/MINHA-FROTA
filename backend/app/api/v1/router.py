"""Agregador das rotas da versao 1."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    abastecimento,
    manutencao,
    movimentacao,
    ocorrencia,
    sessao,
    veiculo,
    vistoria,
)

api_router = APIRouter()
api_router.include_router(sessao.router)
api_router.include_router(veiculo.router)
api_router.include_router(movimentacao.router)
api_router.include_router(vistoria.router)
api_router.include_router(abastecimento.router)
api_router.include_router(ocorrencia.router)
api_router.include_router(manutencao.router)