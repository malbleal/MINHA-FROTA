"""Regras de negocio do documento do veiculo."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.core.errors import NaoEncontrado, RegraNegada
from app.models.anexo import Anexo
from app.models.documento import Documento
from app.models.enums import CategoriaAnexo, TipoDocumento
from app.models.veiculo import Veiculo
from app.repositories.anexo import AnexoRepositorio
from app.repositories.documento import DocumentoRepositorio
from app.schemas.documento import DocumentoAtualizar, DocumentoCriar
from app.services.anexo import AnexoServico, ArquivoEntrada


class DocumentoServico:
    """Orquestra as regras do documento sobre o repositorio."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.documentos = DocumentoRepositorio(db)
        self.anexos = AnexoServico(db)
        self.anexo_repositorio = AnexoRepositorio(db)

    def obter(self, documento_id: int) -> Documento:
        documento = self.documentos.obter(documento_id)
        if documento is None:
            raise NaoEncontrado("Documento nao encontrado.")
        return documento

    def criar(self, dados: DocumentoCriar) -> Documento:
        valores = dados.model_dump()
        self._validar_veiculo(valores.get("veiculo_id"))
        self._validar_periodo(valores.get("emissao"), valores.get("validade"))
        documento = self.documentos.criar(valores)
        self.db.commit()
        return documento

    def atualizar(self, documento_id: int, dados: DocumentoAtualizar) -> Documento:
        documento = self.obter(documento_id)
        valores = dados.model_dump(exclude_unset=True)
        emissao = valores.get("emissao", documento.emissao)
        validade = valores.get("validade", documento.validade)
        self._validar_periodo(emissao, validade)
        self.documentos.atualizar(documento, valores)
        self.db.commit()
        return documento

    def inativar(self, documento_id: int) -> Documento:
        documento = self.obter(documento_id)
        if not documento.ativo:
            return documento
        self.documentos.atualizar(documento, {"ativo": False})
        self.db.commit()
        return documento

    def reativar(self, documento_id: int) -> Documento:
        documento = self.obter(documento_id)
        if documento.ativo:
            return documento
        self.documentos.atualizar(documento, {"ativo": True})
        self.db.commit()
        return documento

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        tipo: TipoDocumento | None = None,
        ativo: bool | None = None,
        validade_ate: date | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Documento], int]:
        itens = list(
            self.documentos.listar(
                veiculo_id=veiculo_id,
                tipo=tipo,
                ativo=ativo,
                validade_ate=validade_ate,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.documentos.contar(
            veiculo_id=veiculo_id,
            tipo=tipo,
            ativo=ativo,
            validade_ate=validade_ate,
        )
        return itens, total

    def anexar(
        self,
        documento_id: int,
        arquivos: Sequence[ArquivoEntrada],
        *,
        usuario_id: int | None,
        referencia: datetime | None = None,
    ) -> list[Anexo]:
        documento = self.obter(documento_id)
        if not arquivos:
            raise RegraNegada("Informe ao menos um arquivo.")
        momento = referencia if referencia is not None else datetime.now(timezone.utc)
        try:
            registrados = [
                self.anexos.registrar(
                    categoria=CategoriaAnexo.DOCUMENTO,
                    arquivo=arquivo,
                    usuario_id=usuario_id,
                    referencia=momento,
                    documento_id=documento.id,
                )
                for arquivo in arquivos
            ]
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return registrados

    def listar_anexos(self, documento_id: int) -> list[Anexo]:
        self.obter(documento_id)
        return list(self.anexo_repositorio.listar_por_documento(documento_id))

    def _validar_veiculo(self, veiculo_id: int | None) -> None:
        if veiculo_id is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        if self.db.get(Veiculo, veiculo_id) is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

    def _validar_periodo(self, emissao: date | None, validade: date | None) -> None:
        if emissao is not None and validade is not None and validade < emissao:
            raise RegraNegada("Validade nao pode ser anterior a emissao.")