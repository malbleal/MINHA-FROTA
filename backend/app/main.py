"""Aplicacao FastAPI do Minha Frota."""
from __future__ import annotations

from fastapi import FastAPI

from app.api.errors import registrar_handlers
from app.api.v1.router import api_router


def criar_app() -> FastAPI:
    """Monta a aplicacao com handler de erros e rotas versionadas."""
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

    return app


app = criar_app()