"""Regras de negocio do cadastro de motorista."""
from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.enums import PerfilUsuario
from app.models.motorista import Motorista
from app.models.unidade import Unidade
from app.models.usuario import Usuario
from app.repositories.motorista import MotoristaRepositorio
from app.schemas.motorista import MotoristaAtualizar, MotoristaCriar


class MotoristaServico:
    """Orquestra as regras do motorista sobre o repositorio."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.motoristas = MotoristaRepositorio(db)

    def obter(self, motorista_id: int) -> Motorista:
        motorista = self.motoristas.obter(motorista_id)
        if motorista is None:
            raise NaoEncontrado("Motorista nao encontrado.")
        return motorista

    def criar(self, dados: MotoristaCriar) -> Motorista:
        valores = dados.model_dump()
        self._validar_unidade(valores.get("unidade_id"))
        self._validar_usuario(valores.get("usuario_id"))
        if self.motoristas.existe_cpf(valores["cpf"]):
            raise Conflito(f"CPF ja cadastrado: {valores['cpf']}.")
        motorista = self.motoristas.criar(valores)
        self.db.commit()
        return motorista

    def atualizar(self, motorista_id: int, dados: MotoristaAtualizar) -> Motorista:
        motorista = self.obter(motorista_id)
        valores = dados.model_dump(exclude_unset=True)
        if "unidade_id" in valores:
            self._validar_unidade(valores["unidade_id"])
        if "usuario_id" in valores:
            self._validar_usuario(valores["usuario_id"], ignorar_id=motorista.id)
        if "cpf" in valores and self.motoristas.existe_cpf(
            valores["cpf"], ignorar_id=motorista.id
        ):
            raise Conflito(f"CPF ja cadastrado: {valores['cpf']}.")
        self.motoristas.atualizar(motorista, valores)
        self.db.commit()
        return motorista

    def inativar(self, motorista_id: int) -> Motorista:
        motorista = self.obter(motorista_id)
        if not motorista.ativo:
            return motorista
        self.motoristas.atualizar(motorista, {"ativo": False})
        self.db.commit()
        return motorista

    def reativar(self, motorista_id: int) -> Motorista:
        motorista = self.obter(motorista_id)
        if motorista.ativo:
            return motorista
        self.motoristas.atualizar(motorista, {"ativo": True})
        self.db.commit()
        return motorista

    def listar(
        self,
        *,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        nome: str | None = None,
        cnh_ate: date | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Motorista], int]:
        itens = list(
            self.motoristas.listar(
                ativo=ativo,
                unidade_id=unidade_id,
                nome=nome,
                cnh_ate=cnh_ate,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.motoristas.contar(
            ativo=ativo,
            unidade_id=unidade_id,
            nome=nome,
            cnh_ate=cnh_ate,
        )
        return itens, total

    def _validar_unidade(self, unidade_id: int | None) -> None:
        if unidade_id is None:
            return
        if self.db.get(Unidade, unidade_id) is None:
            raise NaoEncontrado("Unidade nao encontrada.")

    def _validar_usuario(self, usuario_id: int | None, ignorar_id: int | None = None) -> None:
        if usuario_id is None:
            return
        usuario = self.db.get(Usuario, usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuario nao encontrado.")
        if usuario.perfil is not PerfilUsuario.MOTORISTA:
            raise RegraNegada("O usuario vinculado precisa ter perfil motorista.")
        if self.motoristas.existe_usuario(usuario_id, ignorar_id=ignorar_id):
            raise Conflito("Usuario ja vinculado a outro motorista.")