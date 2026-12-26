"""Confere no OpenAPI as mudancas de dominio solicitadas."""

from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)
print("saude:", cliente.get("/saude").status_code)

esquema = cliente.get("/openapi.json").json()
componentes = esquema["components"]["schemas"]
caminhos = esquema["paths"]


def resolver(no):
    """Segue o $ref do OpenAPI ate o schema real."""
    if isinstance(no, dict) and "$ref" in no:
        return componentes.get(no["$ref"].split("/")[-1], {})
    return no or {}


falhas = []

# 1. movimentacao: o motorista vem da sessao, nao do corpo
corpo_mov = componentes.get("MovimentacaoSolicitar", {}).get("properties", {})
if "motorista_id" in corpo_mov:
    falhas.append("MovimentacaoSolicitar ainda expoe motorista_id")
else:
    print("movimentacao: motorista_id fora do corpo - ok")

# 2. abastecimento: campos do multipart em POST /api/v1/abastecimentos
rota = caminhos.get("/api/v1/abastecimentos", {}).get("post", {})
conteudo = rota.get("requestBody", {}).get("content", {})
formulario = resolver(conteudo.get("multipart/form-data", {}).get("schema", {}))
campos_form = formulario.get("properties", {})
obrigatorios_form = formulario.get("required", [])

print("abastecimento: campos ->", sorted(campos_form))
print("abastecimento: obrigatorios ->", sorted(obrigatorios_form))

esperados = {"litros", "valor_total", "hodometro", "abastecido_em", "arquivos"}
faltando = esperados - set(campos_form)
if faltando:
    falhas.append(f"abastecimento sem campos: {sorted(faltando)}")
extras = set(campos_form) - esperados - {"posto", "valor_litro"}
if extras:
    falhas.append(f"abastecimento com campos extras: {sorted(extras)}")
if "posto" in obrigatorios_form:
    falhas.append("abastecimento ainda exige posto")
else:
    print("abastecimento: posto opcional - ok")

# 3. ocorrencia: tipos
tipos = componentes.get("TipoOcorrencia", {}).get("enum", [])
esperado_tipos = ["arranhao", "batida_leve", "batida_grave", "outro"]
if tipos != esperado_tipos:
    falhas.append(f"TipoOcorrencia inesperado: {tipos}")
else:
    print("ocorrencia: tipos", tipos, "- ok")

print("falhas:", falhas or "nenhuma")