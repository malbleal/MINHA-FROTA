"""Regras do catalogo de destinos das solicitacoes."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.destino import Destino, MovimentacaoDestino
from app.repositories.destino import DestinoRepositorio

LIMITE_DESTINOS_POR_SOLICITACAO = 5
TAMANHO_MAXIMO_NOME = 120


class DestinoServico:
    """Catalogo gerenciado pelo administrador e destinos da solicitacao."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repositorio = DestinoRepositorio(db)

    def listar(self) -> list[Destino]:
        return self.repositorio.listar()

    def criar(self, nome: str) -> Destino:
        limpo = (nome or "").strip()
        if not limpo:
            raise RegraNegada("Informe o nome do destino.")
        if len(limpo) > TAMANHO_MAXIMO_NOME:
            raise RegraNegada(
                f"O nome do destino deve ter no maximo {TAMANHO_MAXIMO_NOME} caracteres."
            )
        if self.repositorio.obter_por_nome(limpo) is not None:
            raise Conflito("Ja existe um destino com esse nome.")
        destino = self.repositorio.criar(limpo)
        self.db.commit()
        return destino

    def renomear(self, destino_id: int, nome: str) -> Destino:
        limpo = (nome or "").strip()
        if not limpo:
            raise RegraNegada("Informe o nome do destino.")
        if len(limpo) > TAMANHO_MAXIMO_NOME:
            raise RegraNegada(
                f"O nome do destino deve ter no maximo {TAMANHO_MAXIMO_NOME} caracteres."
            )
        destino = self.repositorio.obter(destino_id)
        if destino is None:
            raise NaoEncontrado("Destino nao encontrado.")
        existente = self.repositorio.obter_por_nome(limpo)
        if existente is not None and existente.id != destino.id:
            raise Conflito("Ja existe um destino com esse nome.")
        destino.nome = limpo
        self.db.commit()
        self.db.refresh(destino)
        return destino

    def remover(self, destino_id: int) -> None:
        destino = self.repositorio.obter(destino_id)
        if destino is None:
            raise NaoEncontrado("Destino nao encontrado.")
        self.repositorio.remover(destino)
        self.db.commit()

    def validar_nomes(self, nomes: list[str]) -> list[str]:
        """Confere os nomes contra o catalogo e remove repeticoes."""
        validados: list[str] = []
        for nome in nomes or []:
            limpo = (nome or "").strip()
            if not limpo:
                continue
            if self.repositorio.obter_por_nome(limpo) is None:
                raise RegraNegada(f"Destino nao cadastrado: {limpo}.")
            if limpo.lower() not in {item.lower() for item in validados}:
                validados.append(limpo)
        if len(validados) > LIMITE_DESTINOS_POR_SOLICITACAO:
            raise RegraNegada(
                f"Selecione no maximo {LIMITE_DESTINOS_POR_SOLICITACAO} destinos."
            )
        return validados

    def registrar_da_solicitacao(
        self, movimentacao_id: int, nomes: list[str]
    ) -> list[MovimentacaoDestino]:
        """Grava os destinos escolhidos; o commit fica por conta do chamador."""
        registros = [
            MovimentacaoDestino(movimentacao_id=movimentacao_id, nome=nome)
            for nome in self.validar_nomes(nomes)
        ]
        for registro in registros:
            self.db.add(registro)
        if registros:
            self.db.flush()
        return registros

    def nomes_por_movimentacoes(self, ids: list[int]) -> dict[int, list[str]]:
        return self.repositorio.nomes_por_movimentacoes(ids)