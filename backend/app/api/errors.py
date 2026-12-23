"""Traducao dos erros de dominio em respostas HTTP."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.errors import ErroDominio


def registrar_handlers(app: FastAPI) -> None:
    """Registra o handler unico dos erros de dominio."""

    @app.exception_handler(ErroDominio)
    async def tratar_erro_dominio(
        request: Request,
        exc: ErroDominio,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_http,
            content={"detalhe": exc.detalhe},
        )