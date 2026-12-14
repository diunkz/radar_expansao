"""Testes da silver sem banco: as regras críticas estão no SQL.

O resultado das regras é provado no dev: `python -m src.pipeline --modo backfill` e as checagens do spec §10.
"""

import re

import pytest

from src.banco import migrar
from src.comum.config import RAIZ
from src.ingestao.catalogo import IDADES_60_MAIS_E_TOTAL
from src.transformacao import validacoes


def sem_comentarios(sql: str) -> str:
    return " ".join(re.sub(r"--.*", "", sql).split())


def sql_de(arquivo: str) -> str:
    (migration,) = [m for m in migrar.listar_migrations() if m.arquivo == arquivo]
    return migration.sql


@pytest.mark.parametrize("view", ["vw_ibge_agregados_achatado", "vw_bcb_achatado"])
def test_view_que_abre_o_json_e_igual_a_do_spec_e_protege_o_disco(view):
    def corpo(texto: str) -> str:
        inicio = texto.index(f"create or replace view silver.{view} as")
        return sem_comentarios(texto[inicio : texto.index("offset 0;", inicio) + len("offset 0;")])

    assert corpo(sql_de("R10__silver_views.sql")) == corpo((RAIZ / "spec.md").read_text(encoding="utf-8"))


def test_s6_soma_as_9_faixas_do_catalogo_sem_o_total():
    funcao = sem_comentarios(sql_de("R20__fn_carregar_silver.sql"))
    faixas = re.search(r"categorias->>'287' in \(([^)]*)\)", funcao)[1]
    assert re.findall(r"\d+", faixas) == IDADES_60_MAIS_E_TOTAL.split(",")[1:]
    assert "when agregado = 9514 and count(valor) = 9 then sum(valor)" in funcao
    assert "when agregado <> 9514 and count(*) = 1 then min(valor)" in funcao  # categoria misturada vira nulo


def test_s8_usa_a_data_de_sao_paulo():
    for sql in (sql_de("R20__fn_carregar_silver.sql"), validacoes.SQL_Q10):
        assert "at time zone 'America/Sao_Paulo')::date" in sql
        assert "current_date" not in sem_comentarios(sql)


def test_s1_s7_s8_s9_filtros_e_desempates_da_carga():
    funcao = sem_comentarios(sql_de("R20__fn_carregar_silver.sql"))
    assert "b.parametros->>'view' = 'nivelado'" in funcao  # S1: sem isso os códigos vêm nulos
    assert funcao.count("ingerido_em desc, bronze_id desc") == 2  # S7, nos dois fatos
    assert "where a.data <= v_hoje" in funcao  # S8
    assert funcao.count("from conferida where existe") == 2  # S9
    assert funcao.count("from conferida where not existe") == 2  # e o que ficou de fora é contado


def test_carga_abre_o_json_uma_vez_por_fato():
    """A view só aparece dentro do CTE que abre tudo; cruzar direto com ela reabriria o JSON várias vezes."""
    funcao = sem_comentarios(sql_de("R20__fn_carregar_silver.sql"))
    assert funcao.count("with aberto as materialized (") == 2
    assert re.findall(r"from silver\.vw_ibge_agregados_achatado (\w+)", funcao) == ["where", "where"]


def test_carga_so_grava_o_que_mudou():
    funcao = sem_comentarios(sql_de("R20__fn_carregar_silver.sql"))
    assert funcao.count("on conflict") == funcao.count("is distinct from") == funcao.count("insert into") == 5
