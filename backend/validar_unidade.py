"""Confere a rota de unidades e a camada de servico."""

import inspect
import os

from fastapi.testclient import TestClient

from app.api.v1 import unidade as rota_unidade
from app.main import app
from app.services.unidade import UnidadeServico

cliente = TestClient(app)
codigo = os.environ.get("CODIGO_ACESSO", "20262147")
cabecalho = {"X-Codigo-Acesso": codigo}

print("saude:", cliente.get("/saude").status_code)
print("sem codigo:", cliente.get("/api/v1/unidades").status_code)

resposta = cliente.get("/api/v1/unidades", headers=cabecalho)
print("unidades:", resposta.status_code)
if resposta.status_code == 200:
    itens = resposta.json()
    print("total:", len(itens))
    for item in itens:
        print(" -", item["id"], item["nome"], "ativo" if item["ativo"] else "inativo")

filtrado = cliente.get("/api/v1/unidades?ativo=true", headers=cabecalho)
print(
    "ativo=true:",
    filtrado.status_code,
    len(filtrado.json()) if filtrado.status_code == 200 else "-",
)

fonte = inspect.getsource(rota_unidade)
print("rota importa repositorio:", "UnidadeRepositorio" in fonte)
print("rota usa servico:", "UnidadeServico" in fonte)
print("servico tem listar:", hasattr(UnidadeServico, "listar"))
print("servico tem obter:", hasattr(UnidadeServico, "obter"))