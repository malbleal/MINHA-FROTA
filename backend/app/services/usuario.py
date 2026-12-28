"""Regras de negocio do cadastro de usuario."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NaoEncontrado, RegraNegada
from app.core.security import gerar_codigo_acesso
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.repositories.motorista import MotoristaRepositorio
from app.repositories.usuario import UsuarioRepositorio
from app.schemas.motorista import MotoristaCriar
from app.schemas.usuario import UsuarioAtualizar, UsuarioCriar

DIGITOS_CODIGO = 8
TENTATIVAS_CODIGO = 50


def codigo_do_usuario(usuario_id: int) -> str:
    """Codigo de acesso no formato ano vigente (4) mais sufixo aleatorio (4).

    O identificador do usuario nao participa da formacao do codigo.
    """
    return gerar_codigo_acesso()


class UsuarioServico:
    """Orquestra as regras do usuario sobre o repositorio."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.usuarios = UsuarioRepositorio(db)
        self.motoristas = MotoristaRepositorio(db)

    def obter(self, usuario_id: int) -> Usuario:
        usuario = self.usuarios.obter(usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuario nao encontrado.")
        return usuario

    def criar(self, dados: UsuarioCriar, criador: Usuario) -> Usuario:
        valores = dados.model_dump(exclude={"motorista"})
        valores["codigo_acesso"] = self._gerar_codigo_unico()
        valores["criado_por_id"] = criador.id
        try:
            usuario = self.usuarios.criar(valores)
            usuario.codigo_acesso = codigo_do_usuario(usuario.id)
            self.db.flush()
            if dados.motorista is not None:
                self._criar_motorista_vinculado(dados.motorista, usuario)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return usuario

    def _criar_motorista_vinculado(self, dados: MotoristaCriar, usuario: Usuario) -> None:
        if self.motoristas.existe_cpf(dados.cpf):
            raise RegraNegada(f"CPF ja cadastrado: {dados.cpf}.")
        self.motoristas.criar(
            {
                "usuario_id": usuario.id,
                "nome": usuario.nome,
                "cpf": dados.cpf,
                "cnh_numero": dados.cnh_numero,
                "cnh_categoria": dados.cnh_categoria,
                "cnh_validade": dados.cnh_validade,
                "telefone": dados.telefone,
            }
        )

    def atualizar(self, usuario_id: int, dados: UsuarioAtualizar) -> Usuario:
        usuario = self.obter(usuario_id)
        valores = dados.model_dump(exclude_unset=True)
        if "perfil" in valores and valores["perfil"] is not PerfilUsuario.ADMINISTRADOR:
            self._garantir_admin_restante(usuario)
        if valores.get("ativo") is False:
            self._garantir_admin_restante(usuario)
        self.usuarios.atualizar(usuario, valores)
        self.db.commit()
        return usuario

    def inativar(self, usuario_id: int, solicitante: Usuario) -> Usuario:
        usuario = self.obter(usuario_id)
        if usuario.id == solicitante.id:
            raise RegraNegada("Voce nao pode inativar o proprio usuario.")
        if not usuario.ativo:
            return usuario
        self._garantir_admin_restante(usuario)
        self.usuarios.atualizar(usuario, {"ativo": False})
        self.db.commit()
        return usuario

    def reativar(self, usuario_id: int) -> Usuario:
        usuario = self.obter(usuario_id)
        if usuario.ativo:
            return usuario
        self.usuarios.atualizar(usuario, {"ativo": True})
        self.db.commit()
        return usuario

    def listar(
        self,
        *,
        perfil: PerfilUsuario | None = None,
        ativo: bool | None = None,
        nome: str | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Usuario], int]:
        itens = list(
            self.usuarios.listar(
                perfil=perfil,
                ativo=ativo,
                nome=nome,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.usuarios.contar(
            perfil=perfil,
            ativo=ativo,
            nome=nome,
        )
        return itens, total

    def _garantir_admin_restante(self, usuario: Usuario) -> None:
        if usuario.perfil is not PerfilUsuario.ADMINISTRADOR:
            return
        ativos = self.usuarios.contar(perfil=PerfilUsuario.ADMINISTRADOR, ativo=True)
        if ativos <= 1:
            raise RegraNegada("O sistema precisa de ao menos um administrador ativo.")

    def _gerar_codigo_unico(self) -> str:
        for _ in range(TENTATIVAS_CODIGO):
            codigo = gerar_codigo_acesso()
            if not self.usuarios.existe_codigo(codigo):
                return codigo
        raise NaoEncontrado("Nao foi possivel gerar um codigo temporario.")