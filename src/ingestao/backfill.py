"""Carga da bronze: tudo do spec §3 (`ingerir_tudo`, usada pelo pipeline) ou um período de um agregado.

    python -m src.pipeline --modo backfill                             # carga completa
    python -m src.ingestao.backfill --agregado 6579 --periodo 2026     # só um período

Reexecutar não duplica: a resposta igual à que já está na bronze é ignorada.
"""

import argparse
import sys
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from datetime import date
from itertools import groupby
from typing import Any

from sqlalchemy import Engine

from src.comum import config, db
from src.comum.cli import executar_cli
from src.comum.log import obter_logger
from src.ingestao import bronze
from src.ingestao.catalogo import (
    AGREGADOS,
    ANO_INICIAL_BCB,
    LOCALIDADES,
    SERIE_DO_DOLAR,
    SERIES_BCB,
    Agregado,
)
from src.ingestao.cliente_bcb import ClienteBcb
from src.ingestao.cliente_ibge import ClienteIbge
from src.ingestao.requisicao import ClienteHttp, ErroIngestao, ErroSemDados, ErroTemporario, Resposta

LIMITE_FALHAS_SEGUIDAS = 3


class ApiForaDoAr(Exception):
    """Interrompe os pedidos a uma API que falhou várias vezes seguidas."""


class Carga:
    """Grava os pedidos num lote. Um pedido que falha é anotado e não impede os outros."""

    def __init__(self, engine: Engine, lote: bronze.Lote):
        self.engine, self.lote = engine, lote
        self.falhas: list[str] = []
        self.primeiro_erro: ErroIngestao | None = None
        self.seguidas = 0
        self.log = obter_logger(__name__)

    def tentar(self, nome: str, funcao: Callable[..., Any], *args: Any) -> Any:
        """Chama a função. Se a API falhar, anota e devolve None; erro do banco interrompe tudo."""
        try:
            resultado = funcao(*args)
        except ErroIngestao as erro:
            self.log.error("%s: %s", nome, erro)
            self.falhas.append(nome)
            self.primeiro_erro = self.primeiro_erro or erro
            self.seguidas = self.seguidas + 1 if isinstance(erro, ErroTemporario) else 0
            if self.seguidas == LIMITE_FALHAS_SEGUIDAS:
                raise ApiForaDoAr from erro
            return None
        self.seguidas = 0
        return resultado

    def salvar(self, respostas: Iterable[Resposta]) -> None:
        for resposta in respostas:
            nova = bronze.salvar_resposta(self.engine, resposta, self.lote)
            print(f"  {'nova    ' if nova else 'já tinha'} {resposta.url}")

    def localidade(self, ibge: ClienteIbge, recurso: str) -> None:
        self.salvar([ibge.buscar_localidades(recurso)])

    def agregado(self, ibge: ClienteIbge, item: Agregado, periodo: str) -> None:
        for localidades in item.localidades:
            nome = f"{item.codigo} {periodo[:4] if item.lote_anual else periodo}"
            if len(item.localidades) > 1:
                nome += f" {localidades}"
            respostas = ibge.buscar_agregado(
                item.codigo, periodo, item.variaveis, localidades, item.classificacao
            )  # ainda não chamou a API: é um gerador, percorrido em `salvar`
            self.tentar(nome, self.salvar, respostas)

    def serie(self, bcb: ClienteBcb, codigo: str, ano: int, hoje: date) -> None:
        try:
            # Sempre até 31/12: com a data de hoje, a URL mudaria e o ano entraria de novo mesmo sem novidade.
            resposta = bcb.buscar_serie(codigo, date(ano, 1, 1), date(ano, 12, 31))
        except ErroSemDados:
            # Só o dólar, só em janeiro. Em outro caso, aceitar esconderia uma falha do BCB.
            if not (codigo == SERIE_DO_DOLAR and ano == hoje.year and hoje.month == 1):
                raise
            self.lote.avisos.append(f"BCB {codigo} {ano} ainda não tem dados")
            self.log.warning(self.lote.avisos[-1])
            return
        self.salvar([resposta])

    def tudo_do_ibge(self, ibge: ClienteIbge) -> None:
        for recurso in LOCALIDADES:
            self.tentar(f"localidades/{recurso}", self.localidade, ibge, recurso)
        for item in AGREGADOS.values():
            periodos = self.tentar(f"{item.codigo} períodos", ibge.buscar_periodos, item.codigo) or []
            for lote_de_periodos in agrupar_periodos(item, periodos):
                self.agregado(ibge, item, lote_de_periodos)

    def tudo_do_bcb(self, bcb: ClienteBcb, hoje: date) -> None:
        for codigo in SERIES_BCB:
            for ano in range(ANO_INICIAL_BCB, hoje.year + 1):
                self.tentar(f"BCB {codigo} {ano}", self.serie, bcb, codigo, ano, hoje)

    def rodar(self, fonte: str, pedidos: Callable[..., None], *args: Any) -> None:
        """Faz os pedidos de uma API. Se ela estiver fora do ar, desiste dela e anota."""
        self.seguidas = 0
        try:
            pedidos(*args)
        except ApiForaDoAr:
            self.falhas.append(f"{fonte}: o resto, depois de {LIMITE_FALHAS_SEGUIDAS} falhas seguidas")

    def conferir(self) -> None:
        """Falhou algum pedido? Então a carga está incompleta e o lote fecha como 'erro'."""
        if self.falhas:
            raise ErroIngestao(
                f"Carga incompleta. O que chegou está salvo; rode de novo para completar. "
                f"Primeiro erro: {self.primeiro_erro} | Faltou: {'; '.join(self.falhas)}"
            )


def agrupar_periodos(item: Agregado, periodos: list[str]) -> list[str]:
    """Um pedido por período ou, na tabela mensal, um por ano com os meses já publicados."""
    if not item.lote_anual:
        return periodos
    return ["|".join(meses) for _, meses in groupby(periodos, key=lambda periodo: periodo[:4])]


@contextmanager
def abrir_carga(engine: Engine, origem: str, http: ClienteHttp) -> Iterator[Carga]:
    """Abre um lote, conta só as chamadas feitas dentro dele e confere se faltou algo no fim."""
    chamadas_antes = http.qtd_chamadas
    with bronze.execucao(engine, origem) as lote:
        carga = Carga(engine, lote)
        try:
            yield carga
            carga.conferir()
        finally:
            lote.qtd_chamadas = http.qtd_chamadas - chamadas_antes


def ingerir_tudo(engine: Engine, http: ClienteHttp, hoje: date) -> bronze.Lote:
    """Carga completa, IBGE e BCB, num lote só."""
    with abrir_carga(engine, "backfill", http) as carga:
        carga.rodar("IBGE", carga.tudo_do_ibge, ClienteIbge(http))
        carga.rodar("BCB", carga.tudo_do_bcb, ClienteBcb(http), hoje)
    return carga.lote


def ingerir_agregado(engine: Engine, cliente: ClienteIbge, codigo: str, periodo: str) -> bronze.Lote:
    """Busca um período do agregado e grava cada resposta assim que chega."""
    with abrir_carga(engine, "manual", cliente.http) as carga:
        carga.rodar("IBGE", carga.agregado, cliente, AGREGADOS[codigo], periodo)
    return carga.lote


def ingerir(opcoes: argparse.Namespace) -> None:
    alvo = config.obter_alvo(opcoes.alvo)
    print(config.descrever_alvo(alvo))
    db.exigir_confirmacao(alvo, opcoes.confirmar_oficial)
    lote = ingerir_agregado(db.criar_engine(alvo), ClienteIbge(), opcoes.agregado, opcoes.periodo)
    print(f"Chamadas: {lote.qtd_chamadas}. Linhas novas na bronze: {lote.qtd_respostas_novas}.")


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Grava na bronze um período de um agregado do IBGE.")
    leitor.add_argument("--agregado", required=True, choices=sorted(AGREGADOS))
    leitor.add_argument("--periodo", required=True, help="ano (2026) ou mês (202611), conforme a tabela")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    leitor.add_argument("--confirmar-oficial", action="store_true", help="obrigatório para gravar no oficial")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: ingerir(opcoes))


if __name__ == "__main__":
    sys.exit(main())
