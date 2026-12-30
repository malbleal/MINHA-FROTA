"""Montagem do BI a partir dos agregados do repositorio."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import RegraNegada
from app.models.enums import (
    StatusMovimentacao,
    StatusOcorrencia,
    StatusOrdemManutencao,
    TipoOcorrencia,
)
from app.repositories.bi import BiRepositorio
from app.schemas.bi import (
    BiConsumoVeiculo,
    BiCustoVeiculo,
    BiHodometroVeiculo,
    BiPontoSerie,
    BiResumo,
    BiSaida,
)

DIAS_PADRAO = 30
DIAS_MAXIMOS = 366


def _dois(valor: Decimal | None) -> str:
    return "" if valor is None else f"{valor:.2f}".replace(".", ",")


def _tres(valor: Decimal | None) -> str:
    return "" if valor is None else f"{valor:.3f}".replace(".", ",")


class BiServico:
    """Recorta o periodo (e o veiculo) e devolve resumo, serie, quebras e CSV."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.bi = BiRepositorio(db)

    def periodo(self, inicio: date | None, fim: date | None) -> tuple[date, date]:
        """Aplica o padrao de 30 dias quando as pontas nao vem na consulta."""
        final = fim or date.today()
        inicial = inicio or (final - timedelta(days=DIAS_PADRAO - 1))
        return inicial, final

    def _janela(self, inicio: date, fim: date) -> tuple[datetime, datetime]:
        if fim < inicio:
            raise RegraNegada("A data final nao pode ser anterior a inicial.")
        if (fim - inicio).days >= DIAS_MAXIMOS:
            raise RegraNegada(
                f"O periodo maximo do BI e de {DIAS_MAXIMOS} dias."
            )
        return (
            datetime.combine(inicio, time.min),
            datetime.combine(fim + timedelta(days=1), time.min),
        )

    def resumo(
        self, inicio: date, fim: date, veiculo_id: int | None = None
    ) -> BiResumo:
        ini, limite = self._janela(inicio, fim)

        movimentacoes = self.bi.movimentacoes_por_status(ini, limite, veiculo_id)
        abastecimentos, litros, valor_abastecimento = self.bi.abastecimentos_totais(
            ini, limite, veiculo_id
        )
        ordens = self.bi.ordens_por_status(ini, limite, veiculo_id)
        valor_manutencao = self.bi.ordens_concluidas_valor(ini, limite, veiculo_id)
        tipos = self.bi.ocorrencias_por_tipo(ini, limite, veiculo_id)
        status_ocorrencia = self.bi.ocorrencias_por_status(ini, limite, veiculo_id)
        km = self.bi.km_rodados(ini, limite, veiculo_id)

        custo = valor_abastecimento + valor_manutencao

        return BiResumo(
            inicio=inicio,
            fim=fim,
            dias=(fim - inicio).days + 1,
            movimentacoes_total=sum(movimentacoes.values()),
            movimentacoes_encerradas=movimentacoes.get(
                StatusMovimentacao.ENTREGUE.value, 0
            ),
            movimentacoes_canceladas=movimentacoes.get(
                StatusMovimentacao.CANCELADA.value, 0
            ),
            movimentacoes_atrasadas=self.bi.movimentacoes_atrasadas(
                ini, limite, veiculo_id
            ),
            abastecimentos_total=abastecimentos,
            litros_total=litros,
            valor_abastecimento=valor_abastecimento,
            preco_medio_litro=(
                (valor_abastecimento / litros).quantize(Decimal("0.001"))
                if litros
                else None
            ),
            ordens_total=sum(ordens.values()),
            ordens_concluidas=ordens.get(StatusOrdemManutencao.CONCLUIDA.value, 0),
            valor_manutencao=valor_manutencao,
            ocorrencias_total=sum(tipos.values()),
            ocorrencias_abertas=(
                status_ocorrencia.get(StatusOcorrencia.ABERTA.value, 0)
                + status_ocorrencia.get(StatusOcorrencia.EM_ANALISE.value, 0)
            ),
            km_rodados=km,
            km_por_litro=(
                (Decimal(km) / litros).quantize(Decimal("0.001"))
                if litros and km
                else None
            ),
            custo_total=custo,
            custo_por_km=((custo / km).quantize(Decimal("0.01")) if km else None),
        )

    def _serie(
        self,
        inicio: date,
        fim: date,
        ini: datetime,
        limite: datetime,
        veiculo_id: int | None = None,
    ) -> list[BiPontoSerie]:
        saidas = self.bi.serie_saidas(ini, limite, veiculo_id)
        retornos = self.bi.serie_retornos(ini, limite, veiculo_id)
        abastecimentos = self.bi.serie_abastecimentos(ini, limite, veiculo_id)
        abertas = self.bi.serie_ordens_abertas(ini, limite, veiculo_id)
        concluidas = self.bi.serie_ordens_concluidas(ini, limite, veiculo_id)
        ocorrencias = self.bi.serie_ocorrencias(ini, limite, veiculo_id)

        pontos: list[BiPontoSerie] = []
        total = (fim - inicio).days + 1
        for indice in range(total):
            dia = inicio + timedelta(days=indice)
            contagem, litros, valor = abastecimentos.get(
                dia, (0, Decimal("0"), Decimal("0"))
            )
            pontos.append(
                BiPontoSerie(
                    dia=dia,
                    saidas=saidas.get(dia, 0),
                    retornos=retornos.get(dia, 0),
                    abastecimentos=contagem,
                    litros=litros,
                    valor_abastecimento=valor,
                    ordens_abertas=abertas.get(dia, 0),
                    ordens_concluidas=concluidas.get(dia, 0),
                    ocorrencias=ocorrencias.get(dia, 0),
                )
            )
        return pontos

    def _consumo(
        self,
        ini: datetime,
        limite: datetime,
        quantidade: int,
        veiculo_id: int | None = None,
    ) -> list[BiConsumoVeiculo]:
        km = self.bi.km_por_veiculo(ini, limite, veiculo_id)
        itens: list[BiConsumoVeiculo] = []
        for id_veiculo, placa, marca, modelo, total, litros, valor in (
            self.bi.consumo_por_veiculo(ini, limite, quantidade, veiculo_id)
        ):
            rodados = km.get(id_veiculo, 0)
            itens.append(
                BiConsumoVeiculo(
                    veiculo_id=id_veiculo,
                    placa=placa,
                    marca=marca,
                    modelo=modelo,
                    abastecimentos=total,
                    litros=litros,
                    valor=valor,
                    km_rodados=rodados,
                    km_por_litro=(
                        (Decimal(rodados) / litros).quantize(Decimal("0.001"))
                        if litros and rodados
                        else None
                    ),
                    custo_por_km=(
                        (valor / rodados).quantize(Decimal("0.01"))
                        if rodados
                        else None
                    ),
                )
            )
        return itens

    def _custo(
        self,
        ini: datetime,
        limite: datetime,
        quantidade: int,
        veiculo_id: int | None = None,
    ) -> list[BiCustoVeiculo]:
        abastecimento = self.bi.custo_abastecimento_por_veiculo(
            ini, limite, veiculo_id
        )
        manutencao = self.bi.custo_manutencao_por_veiculo(ini, limite, veiculo_id)
        ids = sorted(
            set(abastecimento) | set(manutencao),
            key=lambda chave: (
                abastecimento.get(chave, Decimal("0"))
                + manutencao.get(chave, Decimal("0"))
            ),
            reverse=True,
        )[:quantidade]
        nomes = self.bi.veiculos_por_ids(ids)

        itens: list[BiCustoVeiculo] = []
        for id_veiculo in ids:
            placa, marca, modelo = nomes.get(id_veiculo, ("-", "-", "-"))
            gasto_abastecimento = abastecimento.get(id_veiculo, Decimal("0"))
            gasto_manutencao = manutencao.get(id_veiculo, Decimal("0"))
            itens.append(
                BiCustoVeiculo(
                    veiculo_id=id_veiculo,
                    placa=placa,
                    marca=marca,
                    modelo=modelo,
                    abastecimento=gasto_abastecimento,
                    manutencao=gasto_manutencao,
                    total=gasto_abastecimento + gasto_manutencao,
                )
            )
        return itens

    def _hodometro(self, veiculo_id: int | None = None) -> list[BiHodometroVeiculo]:
        """Numero atual do hodometro de cada veiculo ativo."""
        return [
            BiHodometroVeiculo(
                veiculo_id=id_veiculo,
                placa=placa,
                marca=marca,
                modelo=modelo,
                hodometro_atual=atual,
            )
            for id_veiculo, placa, marca, modelo, atual in self.bi.hodometro_por_veiculo(
                veiculo_id
            )
        ]

    def completo(
        self,
        inicio: date,
        fim: date,
        quantidade: int = 10,
        veiculo_id: int | None = None,
    ) -> BiSaida:
        ini, limite = self._janela(inicio, fim)

        tipos = self.bi.ocorrencias_por_tipo(ini, limite, veiculo_id)
        status_ocorrencia = self.bi.ocorrencias_por_status(ini, limite, veiculo_id)
        status_ordem = self.bi.ordens_por_status(ini, limite, veiculo_id)
        status_movimentacao = self.bi.movimentacoes_por_status(
            ini, limite, veiculo_id
        )

        return BiSaida(
            gerado_em=datetime.now(),
            resumo=self.resumo(inicio, fim, veiculo_id),
            serie=self._serie(inicio, fim, ini, limite, veiculo_id),
            por_tipo_ocorrencia={
                membro.value: tipos.get(membro.value, 0) for membro in TipoOcorrencia
            },
            por_status_ocorrencia={
                membro.value: status_ocorrencia.get(membro.value, 0)
                for membro in StatusOcorrencia
            },
            por_status_ordem={
                membro.value: status_ordem.get(membro.value, 0)
                for membro in StatusOrdemManutencao
            },
            por_status_movimentacao={
                membro.value: status_movimentacao.get(membro.value, 0)
                for membro in StatusMovimentacao
            },
            consumo_por_veiculo=self._consumo(ini, limite, quantidade, veiculo_id),
            custo_por_veiculo=self._custo(ini, limite, quantidade, veiculo_id),
            hodometro_por_veiculo=self._hodometro(veiculo_id),
        )

    def csv(self, inicio: date, fim: date, veiculo_id: int | None = None) -> str:
        dados = self.completo(inicio, fim, veiculo_id=veiculo_id)
        buffer = io.StringIO()
        escritor = csv.writer(buffer, delimiter=";", lineterminator="\r\n")

        escritor.writerow(["Minha Frota - BI operacional"])
        escritor.writerow(
            ["periodo", inicio.strftime("%d/%m/%Y"), fim.strftime("%d/%m/%Y")]
        )
        escritor.writerow(
            ["gerado_em", dados.gerado_em.strftime("%d/%m/%Y %H:%M:%S")]
        )
        escritor.writerow([])

        r = dados.resumo
        escritor.writerow(["Resumo", "Valor"])
        escritor.writerow(["Dias no periodo", r.dias])
        escritor.writerow(["Movimentacoes", r.movimentacoes_total])
        escritor.writerow(["Movimentacoes encerradas", r.movimentacoes_encerradas])
        escritor.writerow(["Movimentacoes canceladas", r.movimentacoes_canceladas])
        escritor.writerow(["Movimentacoes atrasadas", r.movimentacoes_atrasadas])
        escritor.writerow(["Km rodados", r.km_rodados])
        escritor.writerow(["Km por litro", _tres(r.km_por_litro)])
        escritor.writerow(["Abastecimentos", r.abastecimentos_total])
        escritor.writerow(["Litros", _tres(r.litros_total)])
        escritor.writerow(["Valor de abastecimento", _dois(r.valor_abastecimento)])
        escritor.writerow(["Preco medio do litro", _tres(r.preco_medio_litro)])
        escritor.writerow(["Ordens de manutencao", r.ordens_total])
        escritor.writerow(["Ordens concluidas", r.ordens_concluidas])
        escritor.writerow(["Valor de manutencao", _dois(r.valor_manutencao)])
        escritor.writerow(["Ocorrencias", r.ocorrencias_total])
        escritor.writerow(["Ocorrencias em aberto", r.ocorrencias_abertas])
        escritor.writerow(["Custo total", _dois(r.custo_total)])
        escritor.writerow(["Custo por km", _dois(r.custo_por_km)])
        escritor.writerow([])

        escritor.writerow(["Serie diaria"])
        escritor.writerow([
            "Dia", "Saidas", "Retornos", "Abastecimentos", "Litros",
            "Valor abastecimento", "Ordens abertas", "Ordens concluidas",
            "Ocorrencias",
        ])
        for ponto in dados.serie:
            escritor.writerow([
                ponto.dia.strftime("%d/%m/%Y"),
                ponto.saidas,
                ponto.retornos,
                ponto.abastecimentos,
                _tres(ponto.litros),
                _dois(ponto.valor_abastecimento),
                ponto.ordens_abertas,
                ponto.ordens_concluidas,
                ponto.ocorrencias,
            ])
        escritor.writerow([])

        escritor.writerow(["Consumo por veiculo"])
        escritor.writerow([
            "ID Veiculo", "Placa", "Marca/Modelo", "Abastecimentos", "Litros",
            "Valor", "Km rodados", "Km por litro", "Custo por km",
        ])
        for item in dados.consumo_por_veiculo:
            escritor.writerow([
                item.veiculo_id, item.placa, f"{item.marca} {item.modelo}",
                item.abastecimentos,
                _tres(item.litros), _dois(item.valor), item.km_rodados,
                _tres(item.km_por_litro), _dois(item.custo_por_km),
            ])
        escritor.writerow([])

        escritor.writerow(["Custo por veiculo"])
        escritor.writerow([
            "ID Veiculo", "Placa", "Marca/Modelo", "Abastecimento", "Manutencao",
            "Total",
        ])
        for item in dados.custo_por_veiculo:
            escritor.writerow([
                item.veiculo_id, item.placa, f"{item.marca} {item.modelo}",
                _dois(item.abastecimento), _dois(item.manutencao),
                _dois(item.total),
            ])
        escritor.writerow([])

        escritor.writerow(["Hodometro por veiculo"])
        escritor.writerow(["ID Veiculo", "Placa", "Marca/Modelo", "Hodometro atual"])
        for item in dados.hodometro_por_veiculo:
            escritor.writerow([
                item.veiculo_id, item.placa, f"{item.marca} {item.modelo}",
                item.hodometro_atual,
            ])
        escritor.writerow([])

        for titulo, quebra in (
            ("Ocorrencias por tipo", dados.por_tipo_ocorrencia),
            ("Ocorrencias por status", dados.por_status_ocorrencia),
            ("Ordens por status", dados.por_status_ordem),
            ("Movimentacoes por status", dados.por_status_movimentacao),
        ):
            escritor.writerow([titulo])
            for chave, valor in quebra.items():
                escritor.writerow([chave, valor])
            escritor.writerow([])

        return buffer.getvalue()