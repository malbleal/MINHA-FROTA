"""Regras de negocio da movimentacao do veiculo."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflito, NaoEncontrado, RegraNegada
from app.core.security import cnh_bloqueia_saida
from app.models.anotacao_movimentacao import AnotacaoMovimentacao
from app.models.enums import PerfilUsuario, StatusMovimentacao, StatusVeiculo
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
    MovimentacaoIniciar,
    MovimentacaoSolicitar,
)
from app.services.destino import DestinoServico

HORA_LIMITE_EXPEDIENTE = time(22, 0)


class MovimentacaoServico:
    """Solicitacao, aprovacao, viagem e entrega dos veiculos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.movimentacoes = MovimentacaoRepositorio(db)
        self.veiculos = VeiculoRepositorio(db)
        self.motoristas = MotoristaRepositorio(db)
        self.destinos = DestinoServico(db)

    def obter(self, movimentacao_id: int) -> Movimentacao:
        movimentacao = self.movimentacoes.obter(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        return movimentacao

    # -- etapa 1: solicitacao ------------------------------------------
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
        if self.movimentacoes.aberta_do_veiculo(veiculo.id) is not None:
            raise Conflito(
                "Veiculo com solicitacao ou viagem em andamento para outro solicitante."
            )
        if veiculo.status != StatusVeiculo.DISPONIVEL:
            raise Conflito(
                f"Veiculo indisponivel (status {veiculo.status.value})."
            )

        motorista = self._motorista_da_sessao(usuario_solicitante_id)
        if not motorista.ativo:
            raise RegraNegada("Solicitante inativo nao pode pedir veiculo.")
        if self.movimentacoes.aberta_do_motorista(motorista.id) is not None:
            raise Conflito("Solicitante ja possui movimentacao em andamento.")

        movimentacao = self.movimentacoes.criar(
            {
                "veiculo_id": veiculo.id,
                "motorista_id": motorista.id,
                "usuario_solicitante_id": usuario_solicitante_id,
                "status": StatusMovimentacao.PENDENTE,
            }
        )
        self.destinos.registrar_da_solicitacao(movimentacao.id, dados.destinos)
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

    # -- etapa 2: aprovacao pela portaria ------------------------------
    def aprovar(
        self,
        movimentacao_id: int,
        *,
        usuario_portaria_id: int,
        referencia: date | None = None,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.PENDENTE:
            raise Conflito(
                "Somente solicitacao pendente pode ser aprovada "
                f"(status {movimentacao.status.value})."
            )

        motorista = self.db.get(Motorista, movimentacao.motorista_id)
        if motorista is None:
            raise NaoEncontrado("Motorista nao encontrado.")
        if cnh_bloqueia_saida(motorista.cnh_validade, referencia):
            raise RegraNegada("CNH vencida bloqueia a aprovacao.")

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        if veiculo.status != StatusVeiculo.DISPONIVEL:
            raise Conflito(
                f"Veiculo indisponivel (status {veiculo.status.value})."
            )

        self.movimentacoes.atualizar(
            movimentacao,
            {
                "status": StatusMovimentacao.APROVADA,
                "usuario_portaria_id": usuario_portaria_id,
            },
        )
        self.veiculos.atualizar(veiculo, {"status": StatusVeiculo.RESERVADO})
        self.db.commit()
        return movimentacao

    def recusar(self, movimentacao_id: int) -> Movimentacao:
        """Recusa a solicitacao pendente; o veiculo segue disponivel."""
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.PENDENTE:
            raise Conflito(
                "Somente solicitacao pendente pode ser recusada "
                f"(status {movimentacao.status.value})."
            )

        self.movimentacoes.atualizar(
            movimentacao, {"status": StatusMovimentacao.RECUSADA}
        )
        self.db.commit()
        return movimentacao

    # -- etapa 3: hodometro inicial pelo solicitante -------------------
    def iniciar(
        self,
        movimentacao_id: int,
        dados: MovimentacaoIniciar,
        *,
        usuario_id: int,
        perfil: PerfilUsuario | None = None,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        self._garantir_solicitante(movimentacao, usuario_id, perfil)
        if movimentacao.status != StatusMovimentacao.APROVADA:
            raise Conflito(
                "Somente movimentacao aprovada pode iniciar viagem "
                f"(status {movimentacao.status.value})."
            )
        if movimentacao.hodometro_saida is not None:
            raise Conflito(
                "O hodometro inicial ja foi registrado e nao pode ser alterado."
            )

        motorista = self.db.get(Motorista, movimentacao.motorista_id)
        if motorista is None:
            raise NaoEncontrado("Motorista nao encontrado.")
        if cnh_bloqueia_saida(motorista.cnh_validade, None):
            raise RegraNegada("CNH vencida bloqueia a saida.")

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")
        if dados.hodometro_inicial < veiculo.hodometro_atual:
            raise RegraNegada(
                "Hodometro inicial menor que o hodometro atual do veiculo."
            )

        self.movimentacoes.atualizar(
            movimentacao,
            {
                "status": StatusMovimentacao.ATIVO,
                "liberada_em": datetime.now(timezone.utc),
                "hodometro_saida": dados.hodometro_inicial,
            },
        )
        self.veiculos.atualizar(
            veiculo,
            {
                "status": StatusVeiculo.EM_USO,
                "hodometro_atual": dados.hodometro_inicial,
            },
        )
        self.db.commit()
        return movimentacao

    # -- etapa 4: hodometro final e encerramento pelo solicitante ------
    def encerrar(
        self,
        movimentacao_id: int,
        dados: MovimentacaoEncerrar,
        *,
        usuario_id: int,
        perfil: PerfilUsuario | None = None,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        self._garantir_solicitante(movimentacao, usuario_id, perfil)
        if movimentacao.status != StatusMovimentacao.ATIVO:
            raise Conflito(
                "Somente viagem ativa pode ser encerrada "
                f"(status {movimentacao.status.value})."
            )
        if movimentacao.hodometro_saida is None:
            raise RegraNegada(
                "Registre o hodometro inicial antes de encerrar a viagem."
            )
        if dados.hodometro_retorno < movimentacao.hodometro_saida:
            raise RegraNegada(
                "Hodometro final nao pode ser menor que o hodometro inicial."
            )

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        self.movimentacoes.atualizar(
            movimentacao,
            {
                "status": StatusMovimentacao.AGUARDANDO_ENTREGA,
                "encerrada_em": datetime.now(timezone.utc),
                "hodometro_retorno": dados.hodometro_retorno,
            },
        )
        self.veiculos.atualizar(
            veiculo, {"hodometro_atual": dados.hodometro_retorno}
        )
        self.db.commit()
        return movimentacao

    # -- etapa 5: confirmacao de entrega pela portaria -----------------
    def confirmar_entrega(
        self,
        movimentacao_id: int,
        *,
        usuario_portaria_id: int,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if movimentacao.status != StatusMovimentacao.AGUARDANDO_ENTREGA:
            raise Conflito(
                "A entrega so pode ser confirmada depois que o solicitante "
                f"encerrar a viagem (status {movimentacao.status.value})."
            )
        if movimentacao.hodometro_retorno is None:
            raise RegraNegada("Movimentacao sem hodometro final registrado.")

        veiculo = self.veiculos.obter_para_atualizacao(movimentacao.veiculo_id)
        if veiculo is None:
            raise NaoEncontrado("Veiculo nao encontrado.")

        self.movimentacoes.atualizar(
            movimentacao,
            {
                "status": StatusMovimentacao.ENTREGUE,
                "encerrada_em": datetime.now(timezone.utc),
                "usuario_portaria_id": usuario_portaria_id,
            },
        )
        self.veiculos.atualizar(
            veiculo, {"status": StatusVeiculo.DISPONIVEL}
        )
        self.db.commit()
        return movimentacao

    def cancelar(
        self,
        movimentacao_id: int,
        *,
        usuario_id: int,
        perfil: PerfilUsuario,
    ) -> Movimentacao:
        movimentacao = self.movimentacoes.obter_para_atualizacao(movimentacao_id)
        if movimentacao is None:
            raise NaoEncontrado("Movimentacao nao encontrada.")
        if perfil == PerfilUsuario.SOLICITANTE:
            self._garantir_solicitante(movimentacao, usuario_id)
        if movimentacao.status != StatusMovimentacao.PENDENTE:
            raise Conflito(
                "Somente solicitacao pendente pode ser cancelada "
                f"(status {movimentacao.status.value})."
            )

        self.movimentacoes.atualizar(
            movimentacao, {"status": StatusMovimentacao.CANCELADA}
        )
        self.db.commit()
        return movimentacao

    def _garantir_solicitante(
        self,
        movimentacao: Movimentacao,
        usuario_id: int,
        perfil: PerfilUsuario | None = None,
    ) -> None:
        """Somente o solicitante da movimentacao registra hodometros e encerra."""
        if perfil is PerfilUsuario.ADMINISTRADOR:
            return
        if movimentacao.usuario_solicitante_id != usuario_id:
            raise RegraNegada(
                "Somente o solicitante da movimentacao pode fazer isso."
            )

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

    def listar_anotacoes(self, movimentacao_id: int) -> list[AnotacaoMovimentacao]:
        """Anotacoes da movimentacao, mais antigas primeiro, com nome do autor."""
        anotacoes = list(
            self.db.execute(
                select(AnotacaoMovimentacao)
                .where(AnotacaoMovimentacao.movimentacao_id == movimentacao_id)
                .order_by(AnotacaoMovimentacao.criado_em)
            ).scalars()
        )
        ids_usuario = {a.usuario_id for a in anotacoes if a.usuario_id}
        nomes: dict[int, str] = {}
        if ids_usuario:
            nomes = dict(
                self.db.execute(
                    select(Usuario.id, Usuario.nome).where(Usuario.id.in_(ids_usuario))
                ).all()
            )
        for anotacao in anotacoes:
            anotacao.usuario_nome = nomes.get(anotacao.usuario_id)
        return anotacoes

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
        usuario_solicitante_id: int | None = None,
        status: StatusMovimentacao | None = None,
        somente_abertas: bool = False,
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
                usuario_solicitante_id=usuario_solicitante_id,
                status=status,
                somente_abertas=somente_abertas,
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
            usuario_solicitante_id=usuario_solicitante_id,
            status=status,
            somente_abertas=somente_abertas,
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
        modelos: dict[int, str] = {}
        if ids_veiculo:
            linhas_veiculo = self.db.execute(
                select(
                    Veiculo.id, Veiculo.placa, Veiculo.marca, Veiculo.modelo
                ).where(Veiculo.id.in_(ids_veiculo))
            ).all()
            placas = {linha.id: linha.placa for linha in linhas_veiculo}
            modelos = {
                linha.id: f"{linha.marca} {linha.modelo}" for linha in linhas_veiculo
            }

        com_anotacao: set[int] = set()
        if lista:
            com_anotacao = set(
                self.db.execute(
                    select(AnotacaoMovimentacao.movimentacao_id).where(
                        AnotacaoMovimentacao.movimentacao_id.in_(
                            {item.id for item in lista}
                        )
                    )
                ).scalars()
            )

        destinos = self.destinos.nomes_por_movimentacoes(
            [item.id for item in lista]
        )

        for item in lista:
            item.motorista_nome = nomes.get(item.motorista_id)
            item.veiculo_placa = placas.get(item.veiculo_id)
            item.veiculo_marca_modelo = modelos.get(item.veiculo_id)
            item.tem_anotacao = item.id in com_anotacao
            item.destinos = destinos.get(item.id, [])