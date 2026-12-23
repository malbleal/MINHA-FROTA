"""Grava o binario do anexo em disco e devolve os metadados do arquivo.

O banco guarda apenas o caminho relativo; o nome fisico recebe um token para
nao colidir com outro envio do mesmo minuto. O nome logico do anexo continua
sendo montado pelo AnexoServico.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.core.config import get_settings
from app.core.errors import RegraNegada
from app.models.enums import CategoriaAnexo
from app.services.anexo import ArquivoEntrada

CATEGORIAS_COM_FOTO = (CategoriaAnexo.ABASTECIMENTO, CategoriaAnexo.OCORRENCIA)
LIMITE_NOME_ORIGINAL = 255
TAMANHO_TOKEN = 8


class ArmazenamentoArquivos:
    """Mantem o arquivo fora do banco e guarda apenas o caminho relativo."""

    def __init__(
        self,
        raiz: Path | None = None,
        limite_bytes: int | None = None,
    ) -> None:
        config = get_settings()
        self.raiz = Path(raiz) if raiz is not None else Path(config.upload_dir)
        self.limite_bytes = (
            limite_bytes if limite_bytes is not None else config.upload_max_bytes
        )

    def salvar(
        self,
        *,
        categoria: CategoriaAnexo,
        nome_original: str,
        content_type: str,
        conteudo: bytes,
        referencia: datetime | None = None,
    ) -> ArquivoEntrada:
        """Valida, grava e devolve os metadados do arquivo recem-gravado."""
        nome = (nome_original or "").strip()[:LIMITE_NOME_ORIGINAL] or "arquivo"
        tipo = (content_type or "").strip()
        self._validar(categoria, tipo, conteudo)

        momento = referencia if referencia is not None else datetime.now(timezone.utc)
        pasta = self.raiz / categoria.value / f"{momento:%Y-%m}"
        pasta.mkdir(parents=True, exist_ok=True)

        extensao = self._extensao(nome)
        fisico = (
            f"{categoria.value}_{momento:%Y-%m-%d_%H-%M}_"
            f"{uuid4().hex[:TAMANHO_TOKEN]}.{extensao}"
        )
        destino = pasta / fisico
        destino.write_bytes(conteudo)

        return ArquivoEntrada(
            nome_original=nome,
            content_type=tipo,
            tamanho_bytes=len(conteudo),
            caminho=destino.relative_to(self.raiz).as_posix(),
        )

    def remover(self, caminho: str) -> None:
        """Apaga o arquivo do disco; caminho fora da raiz e ignorado."""
        destino = self._resolver(caminho)
        if destino is None:
            return
        try:
            destino.unlink()
        except FileNotFoundError:
            return

    def _resolver(self, caminho: str) -> Path | None:
        if not caminho or not caminho.strip():
            return None
        raiz = self.raiz.resolve()
        destino = (raiz / caminho).resolve()
        if raiz not in destino.parents:
            return None
        return destino

    def _validar(
        self,
        categoria: CategoriaAnexo,
        tipo: str,
        conteudo: bytes,
    ) -> None:
        if not conteudo:
            raise RegraNegada("Arquivo vazio nao pode ser anexado.")
        if len(conteudo) > self.limite_bytes:
            raise RegraNegada(
                f"Arquivo maior que o limite de {self.limite_bytes} bytes."
            )
        if not tipo:
            raise RegraNegada("Tipo do arquivo nao informado.")
        if categoria in CATEGORIAS_COM_FOTO and not tipo.startswith("image/"):
            raise RegraNegada(f"Anexo de {categoria.value} deve ser imagem.")

    @staticmethod
    def _extensao(nome_original: str) -> str:
        if "." not in nome_original:
            return "bin"
        bruto = nome_original.rsplit(".", 1)[1]
        limpo = re.sub(r"[^a-z0-9]", "", bruto.lower())[:10]
        return limpo or "bin"