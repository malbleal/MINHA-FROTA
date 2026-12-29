"""Regras de negocio da vistoria de saida e de retorno."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado
from app.models.enums import MomentoVistoria, StatusMovimentacao
from app.models.vistoria import Vistoria
from app.repositories.movimentacao import MovimentacaoRepositorio
from app.repositories.vistoria import VistoriaRepositorio
from app.schemas.vistoria import VistoriaCriar

STATUS_SAIDA = (
    StatusMovimentacao.PENDENTE,
    StatusMovimentacao.APROVADA,
    StatusMovimentacao.ATIVO,
)


class VistoriaServico:
    """Um checklist por momento, sempre ligado a uma movimentacao."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.vistorias = VistoriaRepositorio(db)
        self.movimentacoes = MovimentacaoRepositorio(db)

    def registrar(
        self,
        movimentacao_id: int,
        dados: VistoriaCriar,
        *,
        usuario_id: int,
    ) -> Vistoria:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")

        self._validar_momento(movimentacao.status, dados.momento)

        if self.vistorias.obter_por_momento(movimentacao.id, dados.momento) is not None:
            raise Conflito(f"Vistoria de {dados.momento.value} ja registrada.")

        try:
            vistoria = self.vistorias.criar(
                {
                    "movimentacao_id": movimentacao.id,
                    "momento": dados.momento,
                    "pneus_ok": dados.pneus_ok,
                    "luzes_ok": dados.luzes_ok,
                    "fluidos_ok": dados.fluidos_ok,
                    "tem_avarias": dados.tem_avarias,
                    "avarias_descricao": dados.avarias_descricao,
                    "tanque_cheio": dados.tanque_cheio,
                    "fracao_tanque": dados.fracao_tanque,
                    "usuario_id": usuario_id,
                }
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return vistoria

    def listar(self, movimentacao_id: int) -> list[Vistoria]:
        return list(self.vistorias.listar_por_movimentacao(movimentacao_id))

    def _validar_momento(
        self,
        status: StatusMovimentacao,
        momento: MomentoVistoria,
    ) -> None:
        if momento == MomentoVistoria.SAIDA:
            if status not in STATUS_SAIDA:
                raise Conflito(
                    "Vistoria de saida exige solicitacao pendente, aprovada "
                    f"ou viagem ativa (status {status.value})."
                )
            return
        if status != StatusMovimentacao.ATIVO:
            raise Conflito(
                "Vistoria de retorno exige viagem ativa "
                f"(status {status.value})."
            )