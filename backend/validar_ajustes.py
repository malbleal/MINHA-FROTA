"""Valida codigo de acesso por id e solicitacao pelo usuario da sessao."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.db.session import SessionLocal
from app.main import app
from app.models.enums import PerfilUsuario
from app.models.motorista import Motorista
from app.models.movimentacao import Movimentacao
from app.models.usuario import Usuario
from app.models.veiculo import Veiculo

cliente = TestClient(app)

PLACA_A = "AJU1A23"
PLACA_B = "AJU2B34"
CPF_A = "11144477735"
NOMES = {
    "administrador": "Ajuste Admin",
    "gestor": "Ajuste Gestor",
    "motorista": "Ajuste Motorista",
    "semvinculo": "Ajuste Sem Vinculo",
}


def limpar() -> None:
    with SessionLocal() as db:
        veiculos = list(
            db.execute(
                select(Veiculo).where(Veiculo.placa.in_([PLACA_A, PLACA_B]))
            ).scalars()
        )
        for veiculo in veiculos:
            ids = list(
                db.execute(
                    select(Movimentacao.id).where(Movimentacao.veiculo_id == veiculo.id)
                ).scalars()
            )
            if ids:
                db.execute(delete(Movimentacao).where(Movimentacao.id.in_(ids)))
            db.execute(delete(Veiculo).where(Veiculo.id == veiculo.id))
        db.execute(delete(Motorista).where(Motorista.cpf == CPF_A))
        db.execute(
            delete(Usuario).where(Usuario.nome.in_(list(NOMES.values())))
        )
        db.commit()


def semear() -> dict[str, int]:
    ids: dict[str, int] = {}
    with SessionLocal() as db:
        for indice, (chave, nome) in enumerate(NOMES.items(), start=1):
            usuario = Usuario(
                nome=nome,
                perfil=PerfilUsuario(chave if chave != "semvinculo" else "motorista"),
                codigo_acesso=f"{90000000 + indice:08d}",
            )
            db.add(usuario)
            db.flush()
            usuario.codigo_acesso = f"{usuario.id:08d}"
            ids[chave] = usuario.id
        db.commit()
    return ids


def cabecalho(usuario_id: int) -> dict[str, str]:
    return {"X-Codigo-Acesso": f"{usuario_id:08d}"}


def main() -> None:
    limpar()
    ids = semear()

    resposta = cliente.get("/api/v1/sessao", headers=cabecalho(ids["motorista"]))
    print("sessao com codigo completo    :", resposta.status_code, resposta.json().get("perfil"))

    resposta = cliente.get(
        "/api/v1/sessao",
        headers={"X-Codigo-Acesso": str(ids["motorista"])},
    )
    print("sessao com id curto           :", resposta.status_code, resposta.json().get("perfil"))

    resposta = cliente.get(
        "/api/v1/sessao",
        headers={"X-Codigo-Acesso": "99999999"},
    )
    print("codigo inexistente            :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        "/api/v1/motoristas",
        json={
            "nome": NOMES["motorista"],
            "cpf": CPF_A,
            "cnh_numero": "12345678901",
            "cnh_categoria": "AB",
            "cnh_validade": (date.today() + timedelta(days=400)).isoformat(),
        },
        headers=cabecalho(ids["gestor"]),
    )
    motorista = resposta.json()
    motorista_id = motorista["id"]
    print("motorista sem usuario         :", resposta.status_code, motorista.get("usuario_id"))

    resposta = cliente.post(
        "/api/v1/veiculos",
        json={"placa": PLACA_A, "marca": "Volvo", "modelo": "FH", "hodometro_atual": 1000},
        headers=cabecalho(ids["gestor"]),
    )
    veiculo_a = resposta.json()["id"]
    resposta = cliente.post(
        "/api/v1/veiculos",
        json={"placa": PLACA_B, "marca": "Volvo", "modelo": "VM", "hodometro_atual": 500},
        headers=cabecalho(ids["gestor"]),
    )
    veiculo_b = resposta.json()["id"]
    print("veiculos de teste             :", veiculo_a, veiculo_b)

    resposta = cliente.post(
        "/api/v1/movimentacoes",
        json={"veiculo_id": veiculo_a},
        headers=cabecalho(ids["semvinculo"]),
    )
    print("usuario sem motorista         :", resposta.status_code, resposta.json().get("detalhe"))

    resposta = cliente.post(
        "/api/v1/movimentacoes",
        json={"veiculo_id": veiculo_a},
        headers=cabecalho(ids["motorista"]),
    )
    mov = resposta.json()
    print("solicitar sem motorista       :", resposta.status_code, mov.get("motorista_id"), mov.get("status"))

    resposta = cliente.post(
        "/api/v1/movimentacoes",
        json={"veiculo_id": veiculo_b, "motorista_id": 999999},
        headers=cabecalho(ids["motorista"]),
    )
    mov_b = resposta.json()
    print("motorista_id ignorado         :", resposta.status_code, mov_b.get("motorista_id"))

    resposta = cliente.get(
        f"/api/v1/motoristas/{motorista_id}",
        headers=cabecalho(ids["gestor"]),
    )
    print("vinculo gravado no pedido     :", resposta.status_code, resposta.json().get("usuario_id") == ids["motorista"])

    limpar()
    print("Validacao concluida.")


if __name__ == "__main__":
    main()