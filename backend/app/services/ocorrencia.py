"""Regras de negocio da ocorrencia."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.models.anexo import Anexo
from app.models.enums import CategoriaAnexo, StatusOcorrencia
from app.models.motorista import Motorista
from app.models.ocorrencia import Ocorrencia
from app.models.veiculo import Veiculo
from app.repositories.movimentacao import STATUS_ABERTOS, MovimentacaoRepositorio
from app.repositories.ocorrencia import OcorrenciaRepositorio
from app.repositories.veiculo import VeiculoRepositorio
from app.schemas.ocorrencia import (
    OcorrenciaAlterarStatus,
    OcorrenciaCriar,
    OcorrenciaVincular,
)
from app.services.anexo import AnexoServico, ArquivoEntrada

TRANSICOES = {
    StatusOcorrencia.ABERTA: (
        StatusOcorrencia.EM_ANALISE,
        StatusOcorrencia.RESOLVIDA,
        StatusOcorrencia.CANCELADA,
    ),
    StatusOcorrencia.EM_ANALISE: (
        StatusOcorrencia.RESOLVIDA,
        StatusOcorrencia.CANCELADA,
    ),
    StatusOcorrencia.RESOLVIDA: (),
    StatusOcorrencia.CANCELADA: (),
}


class OcorrenciaServico:
    """Registro pelo motorista, vinculo e status pela portaria."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ocorrencias = OcorrenciaRepositorio(db)
        self.movimentacoes = MovimentacaoRepositorio(db)
        self.veiculos = VeiculoRepositorio(db)
        self.anexos = AnexoServico(db)

    def obter(self, ocorrencia_id: int) -> Ocorrencia:
        ocorrencia = self.ocorrencias.obter(ocorrencia_id)
        if ocorrencia is None:
            raise NaoEncontrado("Ocorrencia nao encontrada.")
        return ocorrencia

    def registrar(
        self,
        dados: OcorrenciaCriar,
        *,
        usuario_id: int,
        anexos: Sequence[ArquivoEntrada] = (),
        referencia: datetime | None = None,
    ) -> Ocorrencia:
        motorista = self._motorista_do_usuario(usuario_id)
        veiculo = self.veiculos.obter(dados.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        if dados.movimentacao_id is not None:
            movimentacao = self.movimentacoes.obter(dados.movimentacao_id)
            if movimentacao is None:
                raise NaoEncontrado("Movimentacao nao encontrada.")
            if movimentacao.veiculo_id != veiculo.id:
                raise RegraNegada("Movimentacao pertence a outro veiculo.")
            if movimentacao.motorista_id != motorista.id:
                raise RegraNegada("Movimentacao pertence a outro motorista.")
            if movimentacao.status not in STATUS_ABERTOS:
                raise Conflito("Movimentacao ja encerrada.")

        momento = referencia if referencia is not None else datetime.now(timezone.utc)
        try:
            ocorrencia = self.ocorrencias.criar(
                {
                    "id": self.ocorrencias.proximo_id(momento.year),
                    "veiculo_id": veiculo.id,
                    "movimentacao_id": dados.movimentacao_id,
                    "motorista_id": motorista.id,
                    "tipo": dados.tipo,
                    "descricao": dados.descricao,
                    "status": StatusOcorrencia.ABERTA,
                }
            )
            for arquivo in anexos:
                self.anexos.registrar(
                    categoria=CategoriaAnexo.OCORRENCIA,
                    arquivo=arquivo,
                    usuario_id=usuario_id,
                    referencia=momento,
                    ocorrencia_id=ocorrencia.id,
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return ocorrencia

    def anexar(
        self,
        ocorrencia_id: int,
        arquivos: Sequence[ArquivoEntrada],
        *,
        usuario_id: int,
        referencia: datetime | None = None,
    ) -> list[Anexo]:
        ocorrencia = self.obter(ocorrencia_id)
        if ocorrencia.status == StatusOcorrencia.CANCELADA:
            raise Conflito("Ocorrencia cancelada nao recebe anexos.")
        if not arquivos:
            raise RegraNegada("Informe ao menos um arquivo.")

        momento = referencia if referencia is not None else datetime.now(timezone.utc)
        try:
            registrados = [
                self.anexos.registrar(
                    categoria=CategoriaAnexo.OCORRENCIA,
                    arquivo=arquivo,
                    usuario_id=usuario_id,
                    referencia=momento,
                    ocorrencia_id=ocorrencia.id,
                )
                for arquivo in arquivos
            ]
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return registrados

    def listar_anexos(self, ocorrencia_id: int) -> list[Anexo]:
        self.obter(ocorrencia_id)
        return self.anexos.listar_por_ocorrencia(ocorrencia_id)

    def vincular(
        self,
        ocorrencia_id: int,
        dados: OcorrenciaVincular,
        *,
        usuario_id: int,
    ) -> Ocorrencia:
        ocorrencia = self.obter(ocorrencia_id)
        if ocorrencia.movimentacao_id is not None:
            raise Conflito("Ocorrencia ja vinculada a uma movimentacao.")

        movimentacao = self.movimentacoes.obter(dados.movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.veiculo_id != ocorrencia.veiculo_id:
            raise RegraNegada("Movimentacao pertence a outro veiculo.")

        self.ocorrencias.atualizar(
            ocorrencia,
            {
                "movimentacao_id": movimentacao.id,
                "usuario_vinculo_id": usuario_id,
                "vinculada_em": datetime.now(timezone.utc),
            },
        )
        self.db.commit()
        return ocorrencia

    def alterar_status(
        self,
        ocorrencia_id: int,
        dados: OcorrenciaAlterarStatus,
        *,
        usuario_id: int,
    ) -> Ocorrencia:
        ocorrencia = self.obter(ocorrencia_id)
        if dados.status == ocorrencia.status:
            raise Conflito("Ocorrencia ja esta com esse status.")
        if dados.status not in TRANSICOES[ocorrencia.status]:
            raise Conflito(
                f"Transicao nao permitida: {ocorrencia.status.value} "
                f"para {dados.status.value}."
            )
        self.ocorrencias.atualizar(ocorrencia, {"status": dados.status})
        self.db.commit()
        return ocorrencia

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        movimentacao_id: int | None = None,
        tipo=None,
        status: StatusOcorrencia | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        usuario_id: int | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Ocorrencia], int]:
        # Solicitante so ve as proprias ocorrencias: filtra pelo motorista vinculado.
        if usuario_id is not None:
            consulta = select(Motorista).where(Motorista.usuario_id == usuario_id)
            vinculado = self.db.execute(consulta).scalar_one_or_none()
            motorista_id = vinculado.id if vinculado is not None else -1
        itens = list(
            self.ocorrencias.listar(
                veiculo_id=veiculo_id,
                motorista_id=motorista_id,
                movimentacao_id=movimentacao_id,
                tipo=tipo,
                status=status,
                inicio=inicio,
                fim=fim,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.ocorrencias.contar(
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            movimentacao_id=movimentacao_id,
            tipo=tipo,
            status=status,
            inicio=inicio,
            fim=fim,
        )
        return itens, total

    def rotular(self, ocorrencias: Sequence[Ocorrencia] | Ocorrencia) -> None:
        """Anexa placa e marca/modelo do veiculo para exibicao."""
        lista = (
            [ocorrencias] if isinstance(ocorrencias, Ocorrencia) else list(ocorrencias)
        )
        if not lista:
            return
        ids_veiculo = {item.veiculo_id for item in lista}
        veiculos: dict[int, tuple[str, str]] = {}
        if ids_veiculo:
            linhas_veiculo = self.db.execute(
                select(
                    Veiculo.id, Veiculo.placa, Veiculo.marca, Veiculo.modelo
                ).where(Veiculo.id.in_(ids_veiculo))
            ).all()
            veiculos = {
                linha.id: (linha.placa, f"{linha.marca} {linha.modelo}")
                for linha in linhas_veiculo
            }
        for item in lista:
            dados_veiculo = veiculos.get(item.veiculo_id)
            item.veiculo_placa = dados_veiculo[0] if dados_veiculo else None
            item.veiculo_marca_modelo = dados_veiculo[1] if dados_veiculo else None

    def _motorista_do_usuario(self, usuario_id: int) -> Motorista:
        consulta = select(Motorista).where(Motorista.usuario_id == usuario_id)
        motorista = self.db.execute(consulta).scalar_one_or_none()
        if motorista is None:
            raise NaoEncontrado("Usuario sem motorista vinculado.")
        if not motorista.ativo:
            raise RegraNegada("Motorista inativo nao pode registrar ocorrencia.")
        return motorista