"""Valida as rotas de documento do veiculo com TestClient."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.db.session import SessionLocal
from app.main import app
from app.models.anexo import Anexo
from app.models.documento import Documento
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.models.veiculo import Veiculo

cliente = TestClient(app)

CODIGOS = {
    "administrador": "20269101",
    "gestor": "20269102",
    "portaria": "20269103",
}
PLACA = "DOC1A23"


def limpar() -> None:
    with SessionLocal() as db:
        veiculo = db.execute(
            select(Veiculo).where(Veiculo.placa == PLACA)
        ).scalar_one_or_none()
        if veiculo is not None:
            ids = list(
                db.execute(
                    select(Documento.id).where(Documento.veiculo_id == veiculo.id)
                ).scalars()
            )
            if ids:
                anexos = list(
                    db.execute(
                        select(Anexo).where(Anexo.documento_id.in_(ids))
                    ).scalars()
                )
                for anexo in anexos:
                    caminho = Path(anexo.caminho)
                    if caminho.exists():
                        caminho.unlink()
                db.execute(delete(Anexo).where(Anexo.documento_id.in_(ids)))
                db.execute(delete(Documento).where(Documento.id.in_(ids)))
            db.execute(delete(Veiculo).where(Veiculo.id == veiculo.id))
        db.execute(
            delete(Usuario).where(Usuario.codigo_acesso.in_(list(CODIGOS.values())))
        )
        db.commit()


def semear() -> None:
    with SessionLocal() as db:
        for perfil, codigo in CODIGOS.items():
            db.add(
                Usuario(
                    nome=f"Teste {perfil}",
                    perfil=PerfilUsuario(perfil),
                    codigo_acesso=codigo,
                )
            )
        db.commit()


def cabecalho(perfil: str) -> dict[str, str]:
    return {"X-Codigo-Acesso": CODIGOS[perfil]}


def main() -> None:
    limpar()
    semear()

    resposta = cliente.post("/api/v1/documentos", json={"veiculo_id": 1, "tipo": "crlv"})
    print("sem codigo                    :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        "/api/v1/documentos",
        json={"veiculo_id": 1, "tipo": "crlv"},
        headers=cabecalho("portaria"),
    )
    print("portaria cria documento       :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        "/api/v1/veiculos",
        json={"placa": PLACA, "marca": "Scania", "modelo": "R450", "hodometro_atual": 1000},
        headers=cabecalho("gestor"),
    )
    veiculo_id = resposta.json()["id"]
    print("criar veiculo                 :", resposta.status_code, PLACA)

    emissao = date.today() - timedelta(days=200)
    validade = date.today() + timedelta(days=20)
    corpo = {
        "veiculo_id": veiculo_id,
        "tipo": "crlv",
        "numero": "123456789",
        "emissao": emissao.isoformat(),
        "validade": validade.isoformat(),
    }
    resposta = cliente.post("/api/v1/documentos", json=corpo, headers=cabecalho("gestor"))
    documento = resposta.json()
    documento_id = documento["id"]
    print("criar documento               :", resposta.status_code, documento.get("validade"))

    invalido = dict(corpo)
    invalido["emissao"] = date.today().isoformat()
    invalido["validade"] = (date.today() - timedelta(days=10)).isoformat()
    resposta = cliente.post("/api/v1/documentos", json=invalido, headers=cabecalho("gestor"))
    print("validade antes da emissao     :", resposta.status_code)

    resposta = cliente.post(
        "/api/v1/documentos",
        json={"veiculo_id": 999999, "tipo": "ipva"},
        headers=cabecalho("gestor"),
    )
    print("veiculo inexistente           :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.get("/api/v1/documentos", headers=cabecalho("portaria"))
    print("portaria lista documentos     :", resposta.status_code, resposta.json().get("total"))

    resposta = cliente.get(
        "/api/v1/documentos",
        params={"validade_ate": (date.today() + timedelta(days=30)).isoformat()},
        headers=cabecalho("gestor"),
    )
    print("filtro a vencer               :", resposta.status_code, resposta.json().get("total"))

    resposta = cliente.get(
        "/api/v1/documentos",
        params={"validade_ate": (date.today() - timedelta(days=1)).isoformat()},
        headers=cabecalho("gestor"),
    )
    print("filtro vencidos               :", resposta.status_code, resposta.json().get("total"))

    resposta = cliente.get(f"/api/v1/documentos/{documento_id}", headers=cabecalho("gestor"))
    print("obter documento               :", resposta.status_code, resposta.json().get("numero"))

    resposta = cliente.patch(
        f"/api/v1/documentos/{documento_id}",
        json={"numero": "987654321"},
        headers=cabecalho("gestor"),
    )
    print("atualizar numero              :", resposta.status_code, resposta.json().get("numero"))

    resposta = cliente.patch(
        f"/api/v1/documentos/{documento_id}",
        json={"validade": (emissao - timedelta(days=5)).isoformat()},
        headers=cabecalho("gestor"),
    )
    print("validade combinada            :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        f"/api/v1/documentos/{documento_id}/anexos",
        headers=cabecalho("gestor"),
    )
    print("anexo sem arquivo             :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        f"/api/v1/documentos/{documento_id}/anexos",
        files={"arquivos": ("crlv.pdf", b"%PDF-1.4 documento", "application/pdf")},
        headers=cabecalho("gestor"),
    )
    anexos = resposta.json()
    print("anexar documento              :", resposta.status_code, anexos[0].get("nome_arquivo"))

    resposta = cliente.get(
        f"/api/v1/documentos/{documento_id}/anexos",
        headers=cabecalho("portaria"),
    )
    print("listar anexos                 :", resposta.status_code, len(resposta.json()))

    resposta = cliente.post(
        f"/api/v1/documentos/{documento_id}/anexos",
        files={"arquivos": ("crlv.pdf", b"%PDF-1.4", "application/pdf")},
        headers=cabecalho("portaria"),
    )
    print("portaria anexa                :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.delete(f"/api/v1/documentos/{documento_id}", headers=cabecalho("gestor"))
    print("inativar documento            :", resposta.status_code, resposta.json().get("ativo"))

    resposta = cliente.post(
        f"/api/v1/documentos/{documento_id}/reativar",
        headers=cabecalho("gestor"),
    )
    print("reativar documento            :", resposta.status_code, resposta.json().get("ativo"))

    limpar()
    print("Validacao concluida.")


if __name__ == "__main__":
    main()