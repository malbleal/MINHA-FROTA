"""Confere as rotas do painel com TestClient."""

import os

from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)
codigo = os.environ.get("CODIGO_ACESSO", "20262147")
cabecalho = {"X-Codigo-Acesso": codigo}

print("saude:", cliente.get("/saude").status_code)
print("sem codigo:", cliente.get("/api/v1/painel").status_code)

resposta = cliente.get("/api/v1/painel", headers=cabecalho)
print("painel:", resposta.status_code)
if resposta.status_code == 200:
    dados = resposta.json()
    print("indicadores:", sorted(dados["indicadores"]))
    print("alertas cnh:", len(dados["alertas_cnh"]))
    print("alertas documentos:", len(dados["alertas_documentos"]))
    print("movimentacoes recentes:", len(dados["movimentacoes_recentes"]))

totais = cliente.get("/api/v1/painel/totais", headers=cabecalho)
print("totais:", totais.status_code)
if totais.status_code == 200:
    corpo = totais.json()
    for chave in ("veiculos", "movimentacoes", "ordens_manutencao", "ocorrencias"):
        print(chave, corpo[chave])

indicadores = cliente.get("/api/v1/painel/indicadores", headers=cabecalho)
print("indicadores rota:", indicadores.status_code)