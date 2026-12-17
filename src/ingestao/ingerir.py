"""Busca os dados do IBGE e do Banco Central e grava as respostas na bronze, sem transformar."""

import argparse
import json
import os
import sys
import time
import uuid
from datetime import date, timedelta
from pathlib import Path

import psycopg
import requests
from dotenv import load_dotenv

ARQUIVO_ENV = Path(__file__).resolve().parents[2] / ".env"

BASE_IBGE = "https://servicodados.ibge.gov.br"
URL_BCB = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
TIMEOUT = 60
TENTATIVAS = 3

LOCALIDADES = ["regioes", "estados", "municipios"]
SERIES_BCB = {"selic_meta": "432", "cambio_usd": "10813"}
MUNICIPAIS = {
    "populacao": {
        "agregado": "6579",
        "variavel": "9324",
        "iniciais": [2021, 2024, 2025, 2026],
    },
    "pib": {"agregado": "5938", "variavel": "37", "iniciais": [2021, 2022, 2023]},
}
AGREGADO_IPCA = "7060"
INICIO_IPCA = "202001"
INICIO_BCB = date(2020, 1, 1)


class Ingestao:
    def __init__(self, conexao, sessao, execucao_id):
        self.conexao = conexao
        self.sessao = sessao
        self.execucao_id = execucao_id
        self.gravadas = 0
        self.repetidas = 0
        self.falhas = 0

    def coletar(self, fonte, url, parametros, consulta=None):
        """Chama a API e registra o resultado. Devolve o JSON, ou None se falhar."""
        try:
            texto, dados = buscar(self.sessao, url, consulta)
        except (requests.RequestException, ValueError) as erro:
            self.falhas += 1
            mensagem = f"{type(erro).__name__}: {erro}"[:500]
            self.registrar(fonte, url, parametros, None, "erro", mensagem)
            print(f"ERRO {url} {parametros}: {mensagem}", file=sys.stderr)
            return None

        if self.registrar(fonte, url, parametros, texto, "sucesso"):
            self.gravadas += 1
        else:
            self.repetidas += 1
        return dados

    def registrar(self, fonte, url, parametros, payload, status, mensagem=None):
        return self.conexao.execute(
            "select bronze.registrar(%s, %s, %s::jsonb, %s::jsonb, %s, %s, %s)",
            (
                fonte,
                url,
                json.dumps(parametros),
                payload,
                self.execucao_id,
                status,
                mensagem,
            ),
        ).fetchone()[0]


def buscar(sessao, url, consulta=None):
    """Devolve (texto, dados). Levanta erro se não houver HTTP 200 com JSON."""
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resposta = sessao.get(url, params=consulta, timeout=TIMEOUT)
            if resposta.status_code != 200:
                raise requests.HTTPError(f"HTTP {resposta.status_code}")
            return resposta.text, resposta.json()
        except (requests.RequestException, ValueError):
            if tentativa == TENTATIVAS:
                raise
            time.sleep(2**tentativa)


def listar_periodos(ingestao, agregado):
    url = f"{BASE_IBGE}/api/v3/agregados/{agregado}/periodos"
    dados = ingestao.coletar("ibge", url, {"agregado": agregado})
    return None if dados is None else sorted(item["id"] for item in dados)


def escolher_periodos(disponiveis, ultimo):
    return [periodo for periodo in disponiveis if periodo > ultimo]


def ingerir_localidades(ingestao):
    for nivel in LOCALIDADES:
        url = f"{BASE_IBGE}/api/v1/localidades/{nivel}"
        ingestao.coletar("ibge", url, {})


def ingerir_municipais(ingestao, modo, ultimos):
    for indicador, config in MUNICIPAIS.items():
        anos = [str(ano) for ano in config["iniciais"]]
        # Sem nada salvo, o incremental repete a carga inicial.
        if modo == "incremental" and indicador in ultimos:
            disponiveis = listar_periodos(ingestao, config["agregado"])
            anos = escolher_periodos(disponiveis or [], ultimos[indicador])

        for ano in anos:
            url = (
                f"{BASE_IBGE}/api/v3/agregados/{config['agregado']}/periodos/{ano}"
                f"/variaveis/{config['variavel']}"
            )
            parametros = {
                "agregado": config["agregado"],
                "periodo": ano,
                "variavel": config["variavel"],
                "localidades": "N6[all]",
            }
            ingestao.coletar("ibge", url, parametros, {"localidades": "N6[all]"})


def ingerir_ipca(ingestao, modo, ultimos):
    disponiveis = listar_periodos(ingestao, AGREGADO_IPCA)
    if disponiveis is None:
        return

    meses = [mes for mes in disponiveis if mes >= INICIO_IPCA]
    if modo == "incremental" and "ipca" in ultimos:
        meses = escolher_periodos(meses, ultimos["ipca"])
    if not meses:
        return

    intervalo = f"{meses[0]}-{meses[-1]}"
    consulta = {"localidades": "N1[all]", "classificacao": "315[7169]"}
    url = f"{BASE_IBGE}/api/v3/agregados/{AGREGADO_IPCA}/periodos/{intervalo}/variaveis/63|2265"
    parametros = {
        "agregado": AGREGADO_IPCA,
        "periodo": intervalo,
        "variavel": "63|2265",
        **consulta,
    }
    ingestao.coletar("ibge", url, parametros, consulta)


def dividir_janelas(inicio, fim):
    """Quebra o intervalo em janelas de menos de 10 anos, o limite do BCB."""
    while inicio <= fim:
        limite = min(fim, date(inicio.year + 9, 12, 31))
        yield inicio, limite
        inicio = limite + timedelta(days=1)


def ingerir_bcb(ingestao, modo, ultimos):
    for indicador, serie in SERIES_BCB.items():
        inicio = INICIO_BCB
        if modo == "incremental" and indicador in ultimos:
            inicio = date.fromisoformat(ultimos[indicador])

        for de, ate in dividir_janelas(inicio, date.today()):
            consulta = {
                "formato": "json",
                "dataInicial": de.strftime("%d/%m/%Y"),
                "dataFinal": ate.strftime("%d/%m/%Y"),
            }
            url = URL_BCB.format(serie=serie)
            ingestao.coletar("bcb", url, {"serie": serie, **consulta}, consulta)


def ler_argumentos(argumentos=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonte", choices=["ibge", "bcb", "todas"], default="todas")
    parser.add_argument("--modo", choices=["inicial", "incremental"], default="inicial")
    parser.add_argument("--execucao-id", default=None)
    return parser.parse_args(argumentos)


def main(argumentos=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    opcoes = ler_argumentos(argumentos)

    load_dotenv(ARQUIVO_ENV, encoding="utf-8")
    url_banco = os.getenv("DATABASE_URL")
    if not url_banco:
        sys.exit("Erro: DATABASE_URL não definida. Preencha o .env.")

    execucao_id = opcoes.execucao_id or str(uuid.uuid4())
    try:
        with (
            psycopg.connect(
                url_banco, connect_timeout=15, sslmode="require", autocommit=True
            ) as conexao,
            requests.Session() as sessao,
        ):
            ingestao = Ingestao(conexao, sessao, execucao_id)
            ultimos = dict(conexao.execute("select * from bronze.ultimos_periodos()"))
            if opcoes.fonte in ("ibge", "todas"):
                ingerir_localidades(ingestao)
                ingerir_municipais(ingestao, opcoes.modo, ultimos)
                ingerir_ipca(ingestao, opcoes.modo, ultimos)
            if opcoes.fonte in ("bcb", "todas"):
                ingerir_bcb(ingestao, opcoes.modo, ultimos)
    except psycopg.Error as erro:
        sys.exit(
            f"Erro no banco ({type(erro).__name__}): {str(erro).replace(url_banco, '***')}"
        )

    print(
        f"execução {execucao_id}: {ingestao.gravadas} gravadas, "
        f"{ingestao.repetidas} repetidas, {ingestao.falhas} falhas"
    )
    if ingestao.falhas:
        sys.exit(1)


if __name__ == "__main__":
    main()
