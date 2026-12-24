"""Lista, sorteia e valida os codigos de acesso (ano vigente mais 4 digitos)."""
from __future__ import annotations

import argparse
import re

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import gerar_codigo_acesso
from app.db.session import SessionLocal
from app.main import app
from app.models.usuario import Usuario

cliente = TestClient(app)
DIGITOS = 8
PADRAO = re.compile(r"^\d{8}$")


def id_preenchido(usuario_id: int) -> str:
    return f"{usuario_id:0{DIGITOS}d}"


def perfil_de(usuario: Usuario) -> str:
    return str(getattr(usuario.perfil, "value", usuario.perfil))


def sortear_codigo(em_uso: set[str]) -> str:
    while True:
        codigo = gerar_codigo_acesso()
        if codigo not in em_uso:
            return codigo


def carregar() -> list[Usuario]:
    with SessionLocal() as db:
        return list(db.execute(select(Usuario).order_by(Usuario.id)).scalars())


def imprimir(usuarios: list[Usuario]) -> None:
    if not usuarios:
        print("Nenhum usuario na base. Insira o primeiro administrador.")
        return
    print(f"{'id':>4}  {'codigo':<10} {'perfil':<14} {'ativo':<6} nome")
    for usuario in usuarios:
        print(
            f"{usuario.id:>4}  {usuario.codigo_acesso:<10} "
            f"{perfil_de(usuario):<14} {str(usuario.ativo):<6} {usuario.nome}"
        )


def entrar(codigo: str) -> int:
    resposta = cliente.get("/api/v1/sessao", headers={"X-Codigo-Acesso": codigo})
    return resposta.status_code


def validar(usuarios: list[Usuario]) -> None:
    for usuario in usuarios:
        if not usuario.ativo:
            print(f"usuario {usuario.id:>3} : ignorado (inativo)")
            continue
        status = entrar(usuario.codigo_acesso)
        print(f"usuario {usuario.id:>3} : codigo -> {status} (esperado 200)")
        for tentativa in (id_preenchido(usuario.id), str(usuario.id)):
            if tentativa == usuario.codigo_acesso:
                print(f"usuario {usuario.id:>3} : ATENCAO, codigo igual ao id ({tentativa})")
                continue
            status = entrar(tentativa)
            situacao = "ok, id nao entra" if status == 401 else "FALHA, o id ainda entra"
            print(f"usuario {usuario.id:>3} : id '{tentativa}' -> {status} ({situacao})")


def sortear() -> None:
    with SessionLocal() as db:
        usuarios = list(db.execute(select(Usuario).order_by(Usuario.id)).scalars())
        em_uso = {u.codigo_acesso for u in usuarios}
        total = 0
        for usuario in usuarios:
            if usuario.codigo_acesso == id_preenchido(usuario.id):
                novo = sortear_codigo(em_uso)
                em_uso.add(novo)
                print(f"usuario {usuario.id}: {usuario.codigo_acesso} -> {novo}")
                usuario.codigo_acesso = novo
                total += 1
        db.commit()
        print(f"codigos sorteados: {total}")


def definir(usuario_id: int, codigo: str) -> None:
    if not PADRAO.match(codigo):
        raise SystemExit("O codigo deve ter exatamente 8 digitos.")
    if codigo == id_preenchido(usuario_id):
        raise SystemExit("O codigo nao pode ser igual ao id do usuario.")
    with SessionLocal() as db:
        usuario = db.get(Usuario, usuario_id)
        if usuario is None:
            raise SystemExit(f"Usuario {usuario_id} nao encontrado.")
        existente = db.execute(
            select(Usuario).where(Usuario.codigo_acesso == codigo)
        ).scalar_one_or_none()
        if existente is not None and existente.id != usuario_id:
            raise SystemExit("Codigo ja pertence a outro usuario.")
        usuario.codigo_acesso = codigo
        db.commit()
        print(f"codigo do usuario {usuario_id} definido como {codigo}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Codigos de acesso dos usuarios.")
    parser.add_argument("--sortear", action="store_true", help="novo codigo para quem ainda usa o id como codigo")
    parser.add_argument("--definir", nargs=2, metavar=("ID", "CODIGO"), help="grava um codigo especifico")
    argumentos = parser.parse_args()

    if argumentos.sortear:
        sortear()
    if argumentos.definir:
        definir(int(argumentos.definir[0]), argumentos.definir[1])

    usuarios = carregar()
    imprimir(usuarios)
    validar(usuarios)


if __name__ == "__main__":
    main()