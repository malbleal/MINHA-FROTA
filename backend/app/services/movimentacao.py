"""Regras de negocio da movimentacao do veiculo."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.core.security import cnh_bloqueia_saida
from app.models.anotacao_movimentacao import AnotacaoMovimentacao
from app.models.enums import StatusMovimentacao, StatusVeiculo
from app.models.motorista import Motorista
from app.models.movimentacao import Movimentacao
from app.models.usuario import Usuario
from app.models.veiculo import Veiculo
from app.repositories.motorista import MotoristaRepositorio
from app.repositories.movimentacao import MovimentacaoRepositorio
from app.repositories.veiculo import VeiculoRepositorio
from app.schemas.movimentacao import (
    AnotacaoCriar,
    MovimentacaoEncerrar,
    MovimentacaoLiberar,
    MovimentacaoSolicitar,
)

HORA_LIMITE_EXPEDIENTE = time(22, 0)


class MovimentacaoServico:
    """Reserva, liberacao, encerramento e atraso das movimentacoes."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.movimentacoes = MovimentacaoRepositorio(db)
        self.veiculos = VeiculoRepositorio(db)
        self.motoristas = MotoristaRepositorio(db)

    def obter(self, movimentacao_id: int) -> Movimentacao:
        movimentacao = self.movimentacoes.obter(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        return movimentacao

    def solicitar(
        self,
        dados: MovimentacaoSolicitar,
        *,
        usuario_solicitante_id: int,
    ) -> Movimentacao:
        veiculo = self.veiculos.obter_para_atualizacao(dados.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        if not veiculo.ativo:
            raise RegraNegada("Veiculo inativo nao pode ser solicitado.")
        if veiculo.status != StatusVeiculo.DISPONIVEL:
            raise Conflito(
                f"Veiculo indisponivel (status {veiculo.status.value})."
            )
        motorista = self._motorista_da_sessao(usuario_solicitante_id)
        if not motorista.ativo:
            raise RegraNegada("Motorista inativo nao pode solicitar veiculo.")
        if self.movimentacoes.aberta_do_motorista(motorista.id) is not None:
            raise Conflito("Motorista ja possui movimentacao aberta.")

        movimentacao = self.movimentacoes.criar(
            {
                "veiculo_id": veiculo.id,
                "motorista_id": motorista.id,
                "usuario_solicitante_id": usuario_solicitante_id,
                "status": StatusMovimentacao.RESERVADA,
            }
        )
        self.veiculos.atualizar(veiculo, {"status": StatusVeiculo.RESERVADO})
        self.db.commit()
        return movimentacao

    def _motorista_da_sessao(self, usuario_id: int) -> Motorista:
        """Resolve o motorista pelo usuario da sessao, sem aceitar outro nome."""
        motorista = self.motoristas.obter_por_usuario(usuario_id)
        if motorista is not None:
            return motorista
        usuario = self.db.get(Usuario, usuario_id)
        if usuario is None:
            raise NaoEncontrado("Usuario da sessao nao encontrado.")
        consulta = (
            select(Motorista)
            .where(Motorista.usuario_id.is_(None))
            .where(func.lower(Motorista.nome) == usuario.nome.strip().lower())
        )
        motorista = self.db.execute(consulta).scalars().first()
        if motorista is None:
            raise NaoEncontrado(
                "Nenhum motorista vinculado ao usuario da sessao."
            )
        self.motoristas.atualizar(motorista, {"usuario_id": usuario.id})
        return motorista
    def liberar(
        self,
        movimentacao_id: int,
        dados: MovimentacaoLiberar,
        *,
        usuario_portaria_id: int,
        referencia: date | None = None,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.RESERVADA:
            raise Conflito(
                f"Somente reserva pode ser liberada (status {movimentacao.status.value})."
            )

        motorista = self.db.get(Motorista, movimentacao.motorista_id)
        if motorista is None:
            raise NaoEncontrado("Motorista nao encontrado.")
        if cnh_bloqueia_saida(motorista.cnh_validade, referencia):
            raise RegraNegada("CNH vencida bloqueia a saida.")

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        if dados.hodometro_saida < veiculo.hodometro_atual:
            raise RegraNegada(
                "Hodometro de saida menor que o hodometro atual do veiculo."
            )

        self.movimentacoes.atualizar(
            movimentacao,
            {
                "status": StatusMovimentacao.EM_USO,
                "liberada_em": datetime.now(timezone.utc),
                "hodometro_saida": dados.hodometro_saida,
                "usuario_portaria_id": usuario_portaria_id,
            },
        )
        self.veiculos.atualizar(
            veiculo,
            {
                "status": StatusVeiculo.EM_USO,
                "hodometro_atual": dados.hodometro_saida,
            },
        )
        self.db.commit()
        return movimentacao

    def encerrar(
        self,
        movimentacao_id: int,
        dados: MovimentacaoEncerrar,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.EM_USO:
            raise Conflito(
                f"Somente movimentacao em uso pode ser encerrada (status {movimentacao.status.value})."
            )
        if (
            movimentacao.hodometro_saida is not None
            and dados.hodometro_retorno < movimentacao.hodometro_saida
        ):
            raise RegraNegada(
                "Hodometro de retorno menor que o hodometro de saida."
            )

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        self.movimentacoes.atualizar(
            movimentacao,
            {
                "status": StatusMovimentacao.ENCERRADA,
                "encerrada_em": datetime.now(timezone.utc),
                "hodometro_retorno": dados.hodometro_retorno,
            },
        )
        self.veiculos.atualizar(
            veiculo,
            {
                "status": StatusVeiculo.DISPONIVEL,
                "hodometro_atual": dados.hodometro_retorno,
            },
        )
        self.db.commit()
        return movimentacao

    def cancelar(self, movimentacao_id: int) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.RESERVADA:
            raise Conflito(
                f"Somente reserva pode ser cancelada (status {movimentacao.status.value})."
            )

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        self.movimentacoes.atualizar(
            movimentacao,
            {"status": StatusMovimentacao.CANCELADA},
        )
        self.veiculos.atualizar(veiculo, {"status": StatusVeiculo.DISPONIVEL})
        self.db.commit()
        return movimentacao

    def recusar(self, movimentacao_id: int) -> Movimentacao:
        """Recusa a reserva: o veiculo volta a ficar disponivel."""
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.RESERVADA:
            raise Conflito(
                f"Somente reserva pode ser recusada (status {movimentacao.status.value})."
            )

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        self.movimentacoes.atualizar(
            movimentacao,
            {"status": StatusMovimentacao.RECUSADA},
        )
        self.veiculos.atualizar(veiculo, {"status": StatusVeiculo.DISPONIVEL})
        self.db.commit()
        return movimentacao

    def anotar(
        self,
        movimentacao_id: int,
        dados: AnotacaoCriar,
        *,
        usuario_id: int,
    ) -> AnotacaoMovimentacao:
        movimentacao = self.obter(movimentacao_id)
        anotacao = self.movimentacoes.anotar(
            movimentacao_id=movimentacao.id,
            usuario_id=usuario_id,
            texto=dados.texto,
        )
        self.db.commit()
        return anotacao

    def marcar_atrasadas(self, referencia: datetime | None = None) -> int:
        """Marca como atrasadas as movimentacoes abertas apos as 22h."""
        agora = referencia if referencia is not None else datetime.now(timezone.utc)
        limite = agora.replace(
            hour=HORA_LIMITE_EXPEDIENTE.hour,
            minute=HORA_LIMITE_EXPEDIENTE.minute,
            second=0,
            microsecond=0,
        )
        if agora < limite:
            return 0

        pendentes = self.movimentacoes.listar_abertas_ate(limite)
        for movimentacao in pendentes:
            self.movimentacoes.atualizar(movimentacao, {"atrasada": True})
        if pendentes:
            self.db.commit()
        return len(pendentes)

    def listar(
        self,
        *,
        veiculo_id: int | None = None,
        motorista_id: int | None = None,
        status: StatusMovimentacao | None = None,
        atrasada: bool | None = None,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        limite: int = 50,
        deslocamento: int = 0,
    ) -> tuple[list[Movimentacao], int]:
        itens = list(
            self.movimentacoes.listar(
                veiculo_id=veiculo_id,
                motorista_id=motorista_id,
                status=status,
                atrasada=atrasada,
                inicio=inicio,
                fim=fim,
                limite=limite,
                deslocamento=deslocamento,
            )
        )
        total = self.movimentacoes.contar(
            veiculo_id=veiculo_id,
            motorista_id=motorista_id,
            status=status,
            atrasada=atrasada,
            inicio=inicio,
            fim=fim,
        )
        return itens, total

    def rotular(self, movimentacoes: Sequence[Movimentacao] | Movimentacao) -> None:
        """Anexa nomes de exibicao ao objeto: motorista (usuario vinculado) e placa.

        Preenche atributos simples usados pelo schema de saida; nao altera colunas.
        """
        lista = (
            [movimentacoes]
            if isinstance(movimentacoes, Movimentacao)
            else list(movimentacoes)
        )
        if not lista:
            return
        ids_motorista = {item.motorista_id for item in lista}
        ids_veiculo = {item.veiculo_id for item in lista}

        nomes: dict[int, str] = {}
        if ids_motorista:
            linhas = self.db.execute(
                select(Motorista.id, Motorista.nome, Motorista.usuario_id)
                .where(Motorista.id.in_(ids_motorista))
            ).all()
            ids_usuario = {linha.usuario_id for linha in linhas if linha.usuario_id}
            usuarios: dict[int, str] = {}
            if ids_usuario:
                usuarios = dict(
                    self.db.execute(
                        select(Usuario.id, Usuario.nome).where(
                            Usuario.id.in_(ids_usuario)
                        )
                    ).all()
                )
            nomes = {
                linha.id: (usuarios.get(linha.usuario_id) or linha.nome)
                for linha in linhas
            }

        placas: dict[int, str] = {}
        if ids_veiculo:
            placas = dict(
                self.db.execute(
                    select(Veiculo.id, Veiculo.placa).where(Veiculo.id.in_(ids_veiculo))
                ).all()
            )

        for item in lista:
            item.motorista_nome = nomes.get(item.motorista_id)
            item.veiculo_placa = placas.get(item.veiculo_id)