"""Regras S1 a S8. Usa o banco do .env; tudo é desfeito (rollback) ao final de cada teste."""

import json
import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env", encoding="utf-8")

MUNICIPIO = 9999999
IBGE = "https://servicodados.ibge.gov.br/api"
SELIC = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados"


@pytest.fixture
def conexao():
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL não definida")
    with psycopg.connect(url, connect_timeout=15, sslmode="require") as con:
        try:
            yield con
        finally:
            con.rollback()


def inserir(con, endpoint, payload, parametros=None, status="sucesso", minutos=1):
    fonte = "bcb" if "bcb" in endpoint else "ibge"
    return con.execute(
        "insert into bronze.api_responses (source, endpoint, parameters, payload,"
        " ingested_at, execution_id, status)"
        " values (%s, %s, %s::jsonb, %s::jsonb, now() + make_interval(mins => %s),"
        " 'teste', %s) returning id",
        (
            fonte,
            endpoint,
            json.dumps(parametros or {}),
            json.dumps(payload),
            minutos,
            status,
        ),
    ).fetchone()[0]


def inserir_municipio(con):
    municipio = {
        "id": MUNICIPIO,
        "nome": "Município de Teste",
        "microrregiao": None,
        "regiao-imediata": {"regiao-intermediaria": {"UF": {"id": 31}}},
    }
    inserir(con, f"{IBGE}/v1/localidades/municipios", [municipio])


def inserir_populacao(con, serie, **opcoes):
    payload = [
        {
            "id": "9324",
            "resultados": [
                {"series": [{"localidade": {"id": str(MUNICIPIO)}, "serie": serie}]}
            ],
        }
    ]
    parametros = {"agregado": "6579", "variavel": "9324"}
    return inserir(con, f"{IBGE}/v3/agregados/6579", payload, parametros, **opcoes)


def atualizar(con):
    con.execute("select silver.atualizar()")


def populacao(con):
    return con.execute(
        "select data, valor, bronze_id from silver.fato_indicador_municipal"
        " where municipio_id = %s order by data",
        (MUNICIPIO,),
    ).fetchall()


def test_s1_ignora_resposta_com_erro(conexao):
    inserir_municipio(conexao)
    inserir_populacao(conexao, {"2025": "10"}, status="erro")
    atualizar(conexao)
    assert populacao(conexao) == []


def test_s2_s4_achata_e_converte(conexao):
    inserir_municipio(conexao)
    bronze_id = inserir_populacao(conexao, {"2024": "10", "2025": "12"})
    atualizar(conexao)
    assert populacao(conexao) == [
        (date(2024, 1, 1), Decimal(10), bronze_id),
        (date(2025, 1, 1), Decimal(12), bronze_id),
    ]


@pytest.mark.parametrize("texto", ["-", "...", "X", ""])
def test_s3_texto_vira_nulo(conexao, texto):
    inserir_municipio(conexao)
    inserir_populacao(conexao, {"2025": texto})
    atualizar(conexao)
    assert populacao(conexao)[0][1] is None


def test_s5_estado_vem_da_regiao_imediata(conexao):
    inserir_municipio(conexao)
    atualizar(conexao)
    estado = conexao.execute(
        "select estado_id from silver.dim_municipio where municipio_id = %s",
        (MUNICIPIO,),
    ).fetchone()
    assert estado == (31,)


def test_s6_vence_a_ingestao_mais_recente_e_depois_o_maior_id(conexao):
    inserir_municipio(conexao)
    inserir_populacao(conexao, {"2025": "30"}, minutos=3)
    inserir_populacao(conexao, {"2025": "20"}, minutos=2)
    atualizar(conexao)
    assert populacao(conexao)[0][1] == Decimal(30)

    conexao.rollback()
    inserir_municipio(conexao)
    primeiro = inserir_populacao(conexao, {"2025": "1"})
    ultimo = inserir_populacao(conexao, {"2025": "2"})
    mesma_hora = conexao.execute(
        "select count(distinct ingested_at) from bronze.api_responses where id in (%s, %s)",
        (primeiro, ultimo),
    ).fetchone()[0]
    assert mesma_hora == 1
    atualizar(conexao)
    assert populacao(conexao)[0][1:] == (Decimal(2), ultimo)


def test_s7_ignora_data_futura(conexao):
    hoje = date.today()
    futuro = hoje + timedelta(days=30)
    payload = [
        {"data": d.strftime("%d/%m/%Y"), "valor": "99.00"} for d in (hoje, futuro)
    ]
    inserir(conexao, SELIC, payload, {"serie": "432"})
    atualizar(conexao)
    maior = conexao.execute(
        "select max(data) from silver.fato_indicador_macro where indicador = 'selic_meta'"
    ).fetchone()[0]
    assert maior <= hoje


def test_s8_reconstroi_tudo(conexao):
    inserir_municipio(conexao)
    atualizar(conexao)
    conexao.execute("insert into silver.dim_regiao values (99, 'XX', 'Sobra')")
    atualizar(conexao)
    sobra = conexao.execute(
        "select 1 from silver.dim_regiao where regiao_id = 99"
    ).fetchone()
    assert sobra is None
