"""Regras de nomeacao e de vinculo dos anexos."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.errors import RegraNegada
from app.models.anexo import Anexo
from app.models.enums import CategoriaAnexo
from app.repositories.anexo import AnexoRepositorio

VINCULO_POR_CATEGORIA = {
    CategoriaAnexo.ABASTECIMENTO: "abastecimento_id",
    CategoriaAnexo.OCORRENCIA: "ocorrencia_id",
    CategoriaAnexo.DOCUMENTO: "documento_id",
    CategoriaAnexo.MANUTENCAO: "ordem_manutencao_id",
}
CATEGORIAS_COM_FOTO = (CategoriaAnexo.ABASTECIMENTO, CategoriaAnexo.OCORRENCIA)
LIMITE_SEQUENCIA = 99


@dataclass(frozen=True, slots=True)
class ArquivoEntrada:
    """Metadados do arquivo ja gravado em disco pela camada de upload."""

    nome_original: str
    content_type: str
    tamanho_bytes: int
    caminho: str


class AnexoServico:
    """Monta o nome do arquivo e garante o vinculo unico."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.anexos = AnexoRepositorio(db)

    def registrar(
        self,
        *,
        categoria: CategoriaAnexo,
        arquivo: ArquivoEntrada,
        usuario_id: int | None,
        referencia: datetime | None = None,
        abastecimento_id: int | None = None,
        ocorrencia_id: int | None = None,
        documento_id: int | None = None,
        ordem_manutencao_id: int | None = None,
        confirmar: bool = False,
    ) -> Anexo:
        vinculos = {
            "abastecimento_id": abastecimento_id,
            "ocorrencia_id": ocorrencia_id,
            "documento_id": documento_id,
            "ordem_manutencao_id": ordem_manutencao_id,
        }
        preenchidos = [campo for campo, valor in vinculos.items() if valor is not None]
        if len(preenchidos) != 1:
            raise RegraNegada("Anexo exige exatamente um vinculo preenchido.")
        if preenchidos[0] != VINCULO_POR_CATEGORIA[categoria]:
            raise RegraNegada(
                f"Categoria {categoria.value} nao combina com o vinculo informado."
            )

        self._validar_arquivo(categoria, arquivo)

        anexo = self.anexos.criar(
            {
                "categoria": categoria,
                **vinculos,
                "nome_arquivo": self._proximo_nome(
                    categoria, arquivo.nome_original, referencia
                ),
                "nome_original": arquivo.nome_original,
                "content_type": arquivo.content_type,
                "tamanho_bytes": arquivo.tamanho_bytes,
                "caminho": arquivo.caminho,
                "usuario_id": usuario_id,
            }
        )
        if confirmar:
            self.db.commit()
        return anexo

    def listar_por_abastecimento(self, abastecimento_id: int) -> list[Anexo]:
        return list(self.anexos.listar_por_abastecimento(abastecimento_id))

    def listar_por_ocorrencia(self, ocorrencia_id: int) -> list[Anexo]:
        return list(self.anexos.listar_por_ocorrencia(ocorrencia_id))

    def listar_por_ordem_manutencao(self, ordem_manutencao_id: int) -> list[Anexo]:
        return list(self.anexos.listar_por_ordem_manutencao(ordem_manutencao_id))

    def _validar_arquivo(
        self,
        categoria: CategoriaAnexo,
        arquivo: ArquivoEntrada,
    ) -> None:
        if arquivo.tamanho_bytes <= 0:
            raise RegraNegada("Arquivo vazio nao pode ser anexado.")
        if not arquivo.content_type or not arquivo.content_type.strip():
            raise RegraNegada("Tipo do arquivo nao informado.")
        if not arquivo.caminho or not arquivo.caminho.strip():
            raise RegraNegada("Caminho do arquivo nao informado.")
        if (
            categoria in CATEGORIAS_COM_FOTO
            and not arquivo.content_type.startswith("image/")
        ):
            raise RegraNegada(f"Anexo de {categoria.value} deve ser imagem.")

    def _proximo_nome(
        self,
        categoria: CategoriaAnexo,
        nome_original: str,
        referencia: datetime | None,
    ) -> str:
        momento = referencia if referencia is not None else datetime.now(timezone.utc)
        base = f"{categoria.value}_{momento:%Y-%m-%d_%H-%M}"
        extensao = self._extensao(nome_original)
        existentes = set(self.anexos.nomes_com_prefixo(base))

        candidato = f"{base}.{extensao}"
        if candidato not in existentes:
            return candidato

        for sequencia in range(2, LIMITE_SEQUENCIA + 1):
            candidato = f"{base}_{sequencia:02d}.{extensao}"
            if candidato not in existentes:
                return candidato

        raise RegraNegada("Limite de anexos no mesmo minuto atingido.")

    @staticmethod
    def _extensao(nome_original: str) -> str:
        if "." not in nome_original:
            return "bin"
        bruto = nome_original.rsplit(".", 1)[1]
        limpo = re.sub(r"[^a-z0-9]", "", bruto.lower())[:10]
        return limpo or "bin"