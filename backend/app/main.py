"""Aplicacao FastAPI do Minha Frota."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.errors import registrar_handlers
from app.api.v1.router import api_router

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_FRONTEND = RAIZ_PROJETO / "frontend"


def criar_app() -> FastAPI:
    """Monta a aplicacao com handler de erros, rotas versionadas e front-end."""
    app = FastAPI(
        title="Minha Frota",
        version="0.1.0",
        description="Controle de frota: veiculos, movimentacoes e manutencao.",
    )
    registrar_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/saude", tags=["infra"])
    def saude() -> dict[str, str]:
        """Verificacao simples de disponibilidade."""
        return {"status": "ok"}

    if PASTA_FRONTEND.is_dir():
        app.mount("/", StaticFiles(directory=PASTA_FRONTEND, html=True), name="frontend")

    return app


app = criar_app()