"""Valida as rotas de usuario (so administrador) e motorista com TestClient."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.db.session import SessionLocal
from app.main import app
from app.models.enums import PerfilUsuario
from app.models.motorista import Motorista
from app.models.usuario import Usuario

cliente = TestClient(app)

CODIGOS = {
    "administrador": "20269001",
    "gestor": "20269002",
    "portaria": "20269003",
    "motorista": "20269004",
}
CPF_NOVO = "11144477735"


def limpar(extra: int | None = None) -> None:
    with SessionLocal() as db:
        ids = list(
            db.execute(
                select(Usuario.id).where(Usuario.codigo_acesso.in_(list(CODIGOS.values())))
            ).scalars()
        )
        if extra is not None:
            ids.append(extra)
        if ids:
            db.execute(delete(Motorista).where(Motorista.usuario_id.in_(ids)))
            db.execute(delete(Usuario).where(Usuario.id.in_(ids)))
        db.execute(delete(Motorista).where(Motorista.cpf == CPF_NOVO))
        db.commit()


def semear() -> dict[str, int]:
    ids: dict[str, int] = {}
    with SessionLocal() as db:
        for perfil, codigo in CODIGOS.items():
            usuario = Usuario(
                nome=f"Teste {perfil}",
                perfil=PerfilUsuario(perfil),
                codigo_acesso=codigo,
            )
            db.add(usuario)
            db.flush()
            ids[perfil] = usuario.id
        db.commit()
    return ids


def cabecalho(perfil: str) -> dict[str, str]:
    return {"X-Codigo-Acesso": CODIGOS[perfil]}


def main() -> None:
    limpar()
    ids = semear()
    ano = str(date.today().year)

    resposta = cliente.post("/api/v1/usuarios", json={"nome": "Sem codigo", "perfil": "motorista"})
    print("sem codigo                    :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        "/api/v1/usuarios",
        json={"nome": "Portaria cria", "perfil": "motorista"},
        headers=cabecalho("portaria"),
    )
    print("portaria cria usuario         :", resposta.status_code, "(esperado 403)")

    resposta = cliente.post(
        "/api/v1/usuarios",
        json={"nome": "Gestor cria", "perfil": "motorista"},
        headers=cabecalho("gestor"),
    )
    print("gestor cria usuario           :", resposta.status_code, "(esperado 403)")

    resposta = cliente.post(
        "/api/v1/usuarios",
        json={"nome": "Novo Motorista", "perfil": "motorista"},
        headers=cabecalho("administrador"),
    )
    criado = resposta.json()
    codigo = str(criado.get("codigo_acesso", ""))
    print("admin cria usuario            :", resposta.status_code, codigo)
    print("codigo do ano                 :", codigo.startswith(ano), len(codigo))
    usuario_id = criado["id"]

    resposta = cliente.get("/api/v1/usuarios", headers=cabecalho("gestor"))
    print("gestor lista usuarios         :", resposta.status_code, "(esperado 403)")

    resposta = cliente.get("/api/v1/usuarios", headers=cabecalho("administrador"))
    print("admin lista usuarios          :", resposta.status_code, resposta.json().get("total"))

    resposta = cliente.get(f"/api/v1/usuarios/{usuario_id}", headers=cabecalho("administrador"))
    print("obter usuario                 :", resposta.status_code, resposta.json().get("codigo_acesso") == codigo)

    resposta = cliente.patch(
        f"/api/v1/usuarios/{usuario_id}",
        json={"nome": "Novo Motorista Editado"},
        headers=cabecalho("administrador"),
    )
    print("atualizar usuario             :", resposta.status_code, resposta.json().get("nome"))

    resposta = cliente.delete(f"/api/v1/usuarios/{usuario_id}", headers=cabecalho("administrador"))
    print("inativar usuario              :", resposta.status_code, resposta.json().get("ativo"))

    resposta = cliente.post(f"/api/v1/usuarios/{usuario_id}/reativar", headers=cabecalho("administrador"))
    print("reativar usuario              :", resposta.status_code, resposta.json().get("ativo"))

    resposta = cliente.delete(
        f"/api/v1/usuarios/{ids['administrador']}",
        headers=cabecalho("administrador"),
    )
    print("inativar a si mesmo           :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.delete(
        f"/api/v1/usuarios/{ids['administrador']}",
        headers=cabecalho("gestor"),
    )
    print("gestor inativa admin          :", resposta.status_code, "(esperado 403)")

    corpo = {
        "nome": "Motorista Teste",
        "cpf": CPF_NOVO,
        "cnh_numero": "12345678901",
        "cnh_categoria": "AB",
        "cnh_validade": (date.today() + timedelta(days=400)).isoformat(),
        "telefone": "11999990000",
        "usuario_id": usuario_id,
    }
    resposta = cliente.post("/api/v1/motoristas", json=corpo, headers=cabecalho("gestor"))
    motorista = resposta.json()
    print("criar motorista               :", resposta.status_code, motorista.get("cnh_situacao"))
    motorista_id = motorista["id"]

    resposta = cliente.post("/api/v1/motoristas", json=corpo, headers=cabecalho("gestor"))
    print("cpf duplicado                 :", resposta.status_code, resposta.json().get("detalhe"))

    invalido = dict(corpo)
    invalido["cpf"] = "12345678900"
    resposta = cliente.post("/api/v1/motoristas", json=invalido, headers=cabecalho("gestor"))
    print("cpf invalido                  :", resposta.status_code, resposta.json().get("detalhe"))

    outro = dict(corpo)
    outro["cpf"] = "52998224725"
    outro["usuario_id"] = ids["portaria"]
    resposta = cliente.post("/api/v1/motoristas", json=outro, headers=cabecalho("gestor"))
    print("vinculo com portaria          :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.get("/api/v1/motoristas", headers=cabecalho("portaria"))
    print("portaria lista motoristas     :", resposta.status_code, resposta.json().get("total"))

    resposta = cliente.get(f"/api/v1/motoristas/{motorista_id}", headers=cabecalho("portaria"))
    print("portaria ve detalhe           :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.get(
        "/api/v1/motoristas",
        params={"cnh_ate": date.today().isoformat()},
        headers=cabecalho("gestor"),
    )
    print("filtro cnh vencida            :", resposta.status_code, resposta.json().get("total"))

    resposta = cliente.patch(
        f"/api/v1/motoristas/{motorista_id}",
        json={"telefone": "1133334444"},
        headers=cabecalho("gestor"),
    )
    print("atualizar motorista           :", resposta.status_code, resposta.json().get("telefone"))

    resposta = cliente.delete(f"/api/v1/motoristas/{motorista_id}", headers=cabecalho("gestor"))
    print("inativar motorista            :", resposta.status_code, resposta.json().get("ativo"))

    resposta = cliente.post(f"/api/v1/motoristas/{motorista_id}/reativar", headers=cabecalho("gestor"))
    print("reativar motorista            :", resposta.status_code, resposta.json().get("ativo"))

    limpar(usuario_id)
    print("Validacao concluida.")


if __name__ == "__main__":
    main()