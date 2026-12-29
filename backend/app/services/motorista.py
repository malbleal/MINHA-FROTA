"""Regras de negocio do cadastro de motorista."""
from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.enums import PerfilUsuario
from app.models.motorista import Motorista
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
        motorista = self._registrar(dados)
        self.db.commit()
        return motorista

    def criar_vinculado(self, dados: MotoristaCriar, usuario_id: int) -> Motorista:
        """Cria o motorista ja vinculado ao usuario novo, sem commit proprio.

        Usado pelo cadastro de usuario: o commit fica a cargo do chamador, para
        usuario e motorista entrarem na mesma transacao.
        """
        vinculo = dados.model_copy(update={"usuario_id": usuario_id})
        return self._registrar(vinculo)

    def _registrar(self, dados: MotoristaCriar) -> Motorista:
        valores = dados.model_dump()
        self._validar_usuario(valores.get("usuario_id"))
        if self.motoristas.existe_cpf(valores["cpf"]):
            raise Conflito(f"CPF ja cadastrado: {valores['cpf']}.")
        return self.motoristas.criar(valores)

    def atualizar(self, motorista_id: int, dados: MotoristaAtualizar) -> Motorista:
        motorista = self.obter(motorista_id)
        valores = dados.model_dump(exclude_unset=True)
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
        nome: str | None = None,
        cnh_ate: date | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Motorista], int]:
        itens = list(
            self.motoristas.listar(
                ativo=ativo,
                nome=nome,
                cnh_ate=cnh_ate,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.motoristas.contar(
            ativo=ativo,
            nome=nome,
            cnh_ate=cnh_ate,
        )
        return itens, total

    def _validar_usuario(self, usuario_id: int | None, ignorar_id: int | None = None) -> None:
        if usuario_id is None:
            return
        usuario = self.db.get(Usuario, usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuario nao encontrado.")
        if usuario.perfil is not PerfilUsuario.SOLICITANTE:
            raise RegraNegada("O usuario vinculado precisa ter perfil solicitante.")
        if self.motoristas.existe_usuario(usuario_id, ignorar_id=ignorar_id):
            raise Conflito("Usuario ja vinculado a outro motorista.")