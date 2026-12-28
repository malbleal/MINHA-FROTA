"""Confere o lote de remocao da unidade e o acesso de administrador em usuarios."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import delete, inspect

from app.db.session import SessionLocal
from app.main import app
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario

cliente = TestClient(app)
PASTA_APP = Path("app")
PROBLEMAS: list[str] = []
CODIGOS = {"administrador": "20269101", "gestor": "20269102"}


def anotar(ok: bool, mensagem: str) -> None:
    print(("ok    - " if ok else "FALHA - ") + mensagem)
    if not ok:
        PROBLEMAS.append(mensagem)


def fonte_sem_unidade() -> bool:
    restos = []
    for caminho in PASTA_APP.rglob("*.py"):
        if "unidade" in caminho.read_text(encoding="utf-8").lower():
            restos.append(str(caminho))
    if restos:
        print("arquivos com 'unidade':")
        for item in restos:
            print("   ", item)
    return not restos


def semear_usuarios() -> None:
    with SessionLocal() as db:
        db.execute(delete(Usuario).where(Usuario.codigo_acesso.in_(list(CODIGOS.values()))))
        for perfil, codigo in CODIGOS.items():
            db.add(Usuario(nome=f"Lote {perfil}", perfil=PerfilUsuario(perfil), codigo_acesso=codigo))
        db.commit()


def limpar_usuarios() -> None:
    with SessionLocal() as db:
        db.execute(delete(Usuario).where(Usuario.codigo_acesso.in_(list(CODIGOS.values()))))
        db.commit()


def main() -> None:
    anotar(fonte_sem_unidade(), "nenhuma referencia a unidade em app/")

    resposta = cliente.get("/saude")
    anotar(resposta.status_code == 200, f"saude: {resposta.status_code}")

    resposta = cliente.get("/api/v1/unidades")
    anotar(resposta.status_code == 404, f"GET /unidades fora do ar: {resposta.status_code} (esperado 404)")

    semear_usuarios()
    try:
        resposta = cliente.get("/api/v1/usuarios", headers={"X-Codigo-Acesso": CODIGOS["gestor"]})
        anotar(resposta.status_code == 403, f"gestor em /usuarios: {resposta.status_code} (esperado 403)")

        resposta = cliente.get("/api/v1/usuarios", headers={"X-Codigo-Acesso": CODIGOS["administrador"]})
        anotar(resposta.status_code == 200, f"administrador em /usuarios: {resposta.status_code}")

        resposta = cliente.get("/api/v1/sessao", headers={"X-Codigo-Acesso": CODIGOS["administrador"]})
        anotar(
            resposta.status_code == 200 and "unidade_id" not in resposta.json(),
            "sessao responde sem unidade_id",
        )

        with SessionLocal() as db:
            inspetor = inspect(db.connection())
            tabelas = inspetor.get_table_names()
            anotar("unidade" not in tabelas, "tabela unidade removida (se falhou, rode a migration)")
            if "unidade" not in tabelas:
                for tabela in ("usuario", "motorista", "veiculo"):
                    colunas = {coluna["name"] for coluna in inspetor.get_columns(tabela)}
                    anotar("unidade_id" not in colunas, f"{tabela} sem coluna unidade_id")
    finally:
        limpar_usuarios()

    print("resultado:", "TUDO OK" if not PROBLEMAS else f"{len(PROBLEMAS)} problema(s)")
    raise SystemExit(1 if PROBLEMAS else 0)


if __name__ == "__main__":
    main()