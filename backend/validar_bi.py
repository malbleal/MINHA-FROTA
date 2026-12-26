"""Confere as rotas do BI com TestClient."""

import os

from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)
codigo = os.environ.get("CODIGO_ACESSO", "20262147")
cabecalho = {"X-Codigo-Acesso": codigo}

print("saude:", cliente.get("/saude").status_code)
print("sem codigo:", cliente.get("/api/v1/bi").status_code)

resposta = cliente.get("/api/v1/bi", headers=cabecalho)
print("bi:", resposta.status_code)
if resposta.status_code == 200:
    dados = resposta.json()
    print("periodo:", dados["resumo"]["inicio"], "a", dados["resumo"]["fim"])
    print("dias na serie:", len(dados["serie"]))
    print("resumo:", sorted(dados["resumo"]))
    print("tipos ocorrencia:", dados["por_tipo_ocorrencia"])
    print("consumo:", len(dados["consumo_por_veiculo"]))
    print("custo:", len(dados["custo_por_veiculo"]))

resumo = cliente.get("/api/v1/bi/resumo", headers=cabecalho)
print("resumo rota:", resumo.status_code)

csv = cliente.get("/api/v1/bi/exportar.csv", headers=cabecalho)
print("csv:", csv.status_code, csv.headers.get("content-type"))
print("linhas csv:", len(csv.text.splitlines()))

invertido = cliente.get(
    "/api/v1/bi?inicio=2026-12-20&fim=2026-12-01", headers=cabecalho
)
print("periodo invertido:", invertido.status_code, invertido.json())