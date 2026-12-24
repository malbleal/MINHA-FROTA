"""Acesso a dados do usuario."""
from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario


class UsuarioRepositorio:
    """Consultas e escritas da tabela usuario."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obter(self, usuario_id: int) -> Usuario | None:
        return self.db.get(Usuario, usuario_id)

    def obter_por_codigo(self, codigo: str) -> Usuario | None:
        consulta = select(Usuario).where(Usuario.codigo_acesso == codigo)
        return self.db.execute(consulta).scalar_one_or_none()

    def _aplicar_filtros(
        self,
        consulta: Select,
        *,
        perfil: PerfilUsuario | None,
        ativo: bool | None,
        unidade_id: int | None,
        nome: str | None,
    ) -> Select:
        if perfil is not None:
            consulta = consulta.where(Usuario.perfil == perfil)
        if ativo is not None:
            consulta = consulta.where(Usuario.ativo.is_(ativo))
        if unidade_id is not None:
            consulta = consulta.where(Usuario.unidade_id == unidade_id)
        if nome:
            consulta = consulta.where(Usuario.nome.ilike(f"%{nome.strip()}%"))
        return consulta

    def listar(
        self,
        *,
        perfil: PerfilUsuario | None = None,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        nome: str | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> Sequence[Usuario]:
        consulta = self._aplicar_filtros(
            select(Usuario),
            perfil=perfil,
            ativo=ativo,
            unidade_id=unidade_id,
            nome=nome,
        )
        consulta = consulta.order_by(Usuario.nome).limit(limite).offset(deslocamento)
        return self.db.execute(consulta).scalars().all()

    def contar(
        self,
        *,
        perfil: PerfilUsuario | None = None,
        ativo: bool | None = None,
        unidade_id: int | None = None,
        nome: str | None = None,
    ) -> int:
        consulta = self._aplicar_filtros(
            select(func.count(Usuario.id)),
            perfil=perfil,
            ativo=ativo,
            unidade_id=unidade_id,
            nome=nome,
        )
        return int(self.db.execute(consulta).scalar_one())

    def criar(self, dados: dict) -> Usuario:
        usuario = Usuario(**dados)
        self.db.add(usuario)
        self.db.flush()
        return usuario

    def atualizar(self, usuario: Usuario, dados: dict) -> Usuario:
        for campo, valor in dados.items():
            setattr(usuario, campo, valor)
        self.db.flush()
        return usuario

    def existe_codigo(self, codigo: str) -> bool:
        consulta = select(Usuario.id).where(Usuario.codigo_acesso == codigo)
        return self.db.execute(consulta.limit(1)).scalar_one_or_none() is not None