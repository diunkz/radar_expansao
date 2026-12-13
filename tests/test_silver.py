"""Testes da silver sem banco: as regras críticas estão no SQL e o pipeline segue a ordem certa.

O resultado das regras é provado no dev: `python -m src.pipeline --modo backfill` e as checagens do spec §10.
"""

import re

import pytest

from src import pipeline
from src.banco import migrar
from src.comum import config, db
from src.comum.config import RAIZ
from src.ingestao import backfill, bronze
from src.ingestao.catalogo import IDADES_60_MAIS_E_TOTAL
from src.ingestao.requisicao import ErroIngestao
from src.transformacao import executar, validacoes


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
    assert "when count(valor) = 9 then sum(valor)" in funcao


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


LINHA = {"etapa": "dim_uf", "linhas_inseridas": 27, "linhas_atualizadas": 0, "rejeitados": 0}


@pytest.fixture
def passos(monkeypatch):
    """Troca cada etapa do pipeline por uma que só anota que rodou."""
    feitos = []
    lote = bronze.Lote("lote")

    def executar_sql(_, sql, params=None):
        assert sql == executar.CARREGAR_SILVER
        feitos.append("silver")
        return [LINHA]

    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", lambda _: None)
    monkeypatch.setattr(db, "executar_sql", executar_sql)
    monkeypatch.setattr(bronze, "contar_respostas", lambda _: [])
    monkeypatch.setattr(backfill, "ingerir_tudo", lambda *_: feitos.append("bronze") or lote)
    monkeypatch.setattr(validacoes, "validar", lambda _: feitos.append("checagens") or 0)
    return feitos


def test_pipeline_vai_da_bronze_para_a_silver_e_depois_checa(passos, capsys):
    assert pipeline.main(["--modo", "backfill", "--alvo", "dev"]) == 0
    assert passos == ["bronze", "silver", "checagens"]
    assert "dim_uf" in capsys.readouterr().out


def test_carga_incompleta_nao_chega_na_silver(passos, monkeypatch):
    def ingerir_tudo(*_):
        raise ErroIngestao("Carga incompleta")

    monkeypatch.setattr(backfill, "ingerir_tudo", ingerir_tudo)
    assert pipeline.main(["--modo", "backfill", "--alvo", "dev"]) == 1
    assert passos == []


def test_checagem_que_falha_aparece_no_codigo_de_saida(passos, monkeypatch):
    monkeypatch.setattr(validacoes, "validar", lambda _: 1)
    assert pipeline.main(["--modo", "backfill", "--alvo", "dev"]) == 1


def test_silver_no_oficial_exige_confirmacao(passos, capsys):
    assert executar.main(["--alvo", "oficial"]) == 1
    assert passos == []
    assert "--confirmar-oficial" in capsys.readouterr().err
