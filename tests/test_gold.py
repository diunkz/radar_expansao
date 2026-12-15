"""Regras G1 a G12. Troca a silver por dados controlados e desfaz tudo ao final (rollback)."""

import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv(Path(__file__).resolve().parents[1] / ".env", encoding="utf-8")


@pytest.fixture
def conexao():
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL não definida")
    with psycopg.connect(
        url, connect_timeout=15, sslmode="require", row_factory=dict_row
    ) as con:
        try:
            con.execute(
                "truncate silver.fato_indicador_municipal, silver.fato_indicador_macro,"
                " silver.dim_calendario, silver.dim_municipio, silver.dim_estado,"
                " silver.dim_regiao"
            )
            con.execute("insert into silver.dim_regiao values (3, 'SE', 'Sudeste')")
            con.execute(
                "insert into silver.dim_estado values (31, 'MG', 'Minas Gerais', 3)"
            )
            con.execute(
                "insert into silver.dim_calendario select d::date, extract(year from d),"
                " extract(quarter from d), extract(month from d) from generate_series("
                "date '2020-01-01', current_date + 60, interval '1 day') d"
            )
            yield con
        finally:
            con.rollback()


def municipio(con, codigo, populacao, pib=None):
    """populacao e pib são dicionários {ano: valor}."""
    con.execute(
        "insert into silver.dim_municipio values (%s, %s, 31)", (codigo, f"M{codigo}")
    )
    for indicador, serie in (("populacao", populacao), ("pib", pib or {})):
        for ano, valor in serie.items():
            con.execute(
                "insert into silver.fato_indicador_municipal values (%s, %s, %s, %s, 'u',"
                " (select min(id) from bronze.api_responses))",
                (codigo, indicador, date(ano, 1, 1), valor),
            )


def macro(con, indicador, dia, valor):
    con.execute(
        "insert into silver.fato_indicador_macro values (%s, %s, %s, 'u',"
        " (select min(id) from bronze.api_responses))",
        (indicador, dia, valor),
    )


def calcular(con):
    con.execute("select gold.atualizar()")
    linhas = con.execute("select * from gold.indicadores_municipio").fetchall()
    return {linha["municipio_id"]: linha for linha in linhas}


def ranking(con):
    return con.execute(
        "select * from gold.ranking_expansao order by posicao"
    ).fetchall()


def populacao(inicial, atual):
    return {2021: inicial, 2024: inicial, 2025: atual, 2026: atual}


def test_g1_g2_anos_de_referencia(conexao):
    municipio(
        conexao, 1, {2021: 1, 2024: 100, 2025: 110, 2026: 120}, {2022: 1, 2023: 6}
    )
    linha = calcular(conexao)[1]
    assert (linha["ano_populacao"], linha["ano_inicial"]) == (2026, 2024)
    assert (linha["ano_pib"], linha["ano_populacao_pib"]) == (2023, 2024)


def test_g2_usa_o_mesmo_ano_quando_ha_populacao(conexao):
    municipio(conexao, 1, {2023: 100, 2024: 200, 2026: 200}, {2023: 6})
    assert calcular(conexao)[1]["ano_populacao_pib"] == 2023


def test_g3_g4_g5_indicadores(conexao):
    municipio(conexao, 1, populacao(100, 125), {2023: 6})
    municipio(conexao, 2, populacao(300, 300), {2023: 6})
    municipio(conexao, 3, populacao(900, 900))  # sem PIB, fora da média do estado
    linhas = calcular(conexao)
    assert linhas[1]["pib_per_capita"] == 60
    assert linhas[1]["pib_per_capita_uf"] == 30
    assert linhas[1]["acima_media_uf"] is True
    assert linhas[2]["acima_media_uf"] is False
    assert linhas[1]["crescimento_pct"] == 25
    assert linhas[3]["acima_media_uf"] is None


def test_g6_elegibilidade_com_limites_inclusivos(conexao):
    pib = {2023: 1000}
    municipio(conexao, 1, populacao(50000, 50000), pib)
    municipio(conexao, 2, populacao(500000, 500000), pib)
    municipio(conexao, 3, populacao(49999, 49999), pib)
    municipio(conexao, 4, populacao(500001, 500001), pib)
    municipio(conexao, 5, populacao(60000, 60000))
    municipio(conexao, 6, {2024: None, 2026: 60000}, pib)
    municipio(conexao, 7, {2024: 60000, 2026: None}, pib)
    linhas = calcular(conexao)
    assert [c for c, linha in linhas.items() if linha["elegivel"]] == [1, 2]
    assert linhas[3]["motivo_exclusao"] == "população fora da faixa de 50 mil a 500 mil"
    assert linhas[5]["motivo_exclusao"] == "sem PIB per capita"
    assert linhas[6]["motivo_exclusao"] == "sem população no ano inicial"
    assert linhas[7]["motivo_exclusao"] == "sem população no último ano"
    assert linhas[6]["crescimento_pct"] is None


def test_g7_g8_g9_notas_pesos_e_posicao(conexao):
    municipio(
        conexao, 1, populacao(100000, 100000), {2023: 3000000}
    )  # maior PIB per capita
    municipio(conexao, 2, populacao(100000, 150000), {2023: 2000000})  # cresceu mais
    municipio(conexao, 3, populacao(200000, 200000), {2023: 2000000})  # maior população
    calcular(conexao)
    linhas = {linha["municipio_id"]: linha for linha in ranking(conexao)}
    assert linhas[1]["nota_pib_per_capita"] == 100
    assert linhas[2]["nota_crescimento"] == 100
    assert linhas[3]["nota_populacao"] == 100
    assert linhas[2]["nota_final"] == Decimal(70)  # 0,4*100 + 0,3*50 + 0,3*50
    assert linhas[1]["nota_final"] == linhas[3]["nota_final"] == Decimal(30)
    assert [linha["municipio_id"] for linha in ranking(conexao)] == [
        2,
        3,
        1,
    ]  # empate em 30: maior população
    assert linhas[2]["versao_formula"] == "v1"


def test_g9_empate_desempata_por_populacao_e_codigo(conexao):
    for codigo in (2, 1):
        municipio(conexao, codigo, populacao(100000, 100000), {2023: 1000})
    calcular(conexao)
    assert [linha["municipio_id"] for linha in ranking(conexao)] == [1, 2]


def contexto(con, indicador, mes):
    con.execute("select gold.atualizar()")
    return con.execute(
        "select * from gold.contexto_macro where indicador = %s and mes = %s",
        (indicador, mes),
    ).fetchone()


def test_g10_agregacao_mensal(conexao):
    macro(conexao, "selic_meta", date(2025, 3, 1), 10)
    macro(conexao, "selic_meta", date(2025, 3, 31), 11)
    macro(conexao, "cambio_usd", date(2025, 3, 3), 5)
    macro(conexao, "cambio_usd", date(2025, 3, 4), 6)
    macro(conexao, "ipca_12m", date(2025, 3, 1), 4)
    assert contexto(conexao, "selic_meta", date(2025, 3, 1))["valor"] == 11
    assert contexto(conexao, "cambio_usd", date(2025, 3, 1))["valor"] == Decimal("5.5")
    assert contexto(conexao, "ipca_12m", date(2025, 3, 1))["valor"] == 4


@pytest.mark.parametrize(
    ("selic", "ipca", "dolar", "esperado"),
    [
        (9, 3, 6, "expandir agora"),
        (9, 3, 4, "expandir agora"),
        (9, 4, 6, "esperar"),
        (10, 4, 5, "esperar"),
    ],
)
def test_g11_g12_variacao_sinal_e_recomendacao(conexao, selic, ipca, dolar, esperado):
    antes, depois = date(2024, 3, 1), date(2025, 3, 1)
    for indicador, de, para in (
        ("selic_meta", 10, selic),
        ("ipca_12m", 4, ipca),
        ("cambio_usd", 5, dolar),
    ):
        macro(conexao, indicador, antes, de)
        macro(conexao, indicador, depois, para)
    linha = contexto(conexao, "cambio_usd", depois)
    assert linha["variacao_12m"] == (dolar - 5) * 20
    assert linha["sinal"] == {6: "desfavoravel", 4: "favoravel", 5: "estavel"}[dolar]
    assert linha["recomendacao"] == esperado


def test_g12_mes_parcial_ou_incompleto_nao_tem_recomendacao(conexao):
    atual = date.today().replace(day=1)
    anterior = atual.replace(year=atual.year - 1)
    for indicador in ("selic_meta", "ipca_12m", "cambio_usd"):
        macro(conexao, indicador, anterior, 2)
        macro(conexao, indicador, atual, 1)
    ultimo_mes = atual - timedelta(days=1)
    macro(conexao, "selic_meta", ultimo_mes.replace(day=1), 1)
    linha = contexto(conexao, "selic_meta", atual)
    assert linha["mes_parcial"] is True
    assert linha["recomendacao"] is None
    assert (
        contexto(conexao, "selic_meta", ultimo_mes.replace(day=1))["recomendacao"]
        is None
    )


def test_validar_lanca_erro_quando_a_nota_nao_confere(conexao):
    municipio(conexao, 1, populacao(100000, 100000), {2023: 1000})
    for indicador in ("selic_meta", "cambio_usd", "ipca_mensal", "ipca_12m"):
        macro(conexao, indicador, date(2025, 3, 1), 1)
    calcular(conexao)
    conexao.execute("select gold.validar()")
    conexao.execute("update gold.ranking_expansao set nota_final = nota_final + 1")
    with pytest.raises(psycopg.errors.RaiseException, match="nota_final"):
        conexao.execute("select gold.validar()")
