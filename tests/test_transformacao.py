"""Testes da ordem do pipeline: bronze, silver, checagens, gold, checagens. Dado ruim para no caminho."""

import pytest

from src import pipeline
from src.comum import config, db
from src.ingestao import backfill, bronze
from src.ingestao.requisicao import ErroIngestao
from src.transformacao import executar, validacoes

ANTES, DEPOIS = "checagens antes da gold", "checagens depois da gold"
TUDO = ["silver", ANTES, "gold", DEPOIS, "resumo"]
CARGAS = {
    executar.CARREGAR_SILVER: (
        "silver",
        {"etapa": "dim_uf", "linhas_inseridas": 27, "linhas_atualizadas": 0, "rejeitados": 0},
    ),
    executar.CARREGAR_GOLD: ("gold", {"etapa": "ranking_expansao", "linhas": 5571}),
}


@pytest.fixture
def falha():
    """Conjunto de checagens que deve falhar no teste."""
    return set()


@pytest.fixture
def passos(monkeypatch, falha):
    """Troca cada etapa por uma que só anota que rodou."""
    feitos = []

    def executar_sql(_, sql, params=None):
        etapa, linha = CARGAS[sql]
        feitos.append(etapa)
        return [linha]

    def validar(_, checagens):
        momento = {id(validacoes.ANTES_DA_GOLD): ANTES, id(validacoes.DEPOIS_DA_GOLD): DEPOIS}[id(checagens)]
        feitos.append(momento)
        return int(momento in falha)

    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", lambda _: None)
    monkeypatch.setattr(db, "executar_sql", executar_sql)
    monkeypatch.setattr(bronze, "contar_respostas", lambda _: [])
    monkeypatch.setattr(backfill, "ingerir_tudo", lambda *_: feitos.append("bronze") or bronze.Lote("lote"))
    monkeypatch.setattr(validacoes, "validar", validar)
    monkeypatch.setattr(executar, "mostrar_resultado", lambda _: feitos.append("resumo"))
    return feitos


def rodar_pipeline() -> int:
    return pipeline.main(["--modo", "backfill", "--alvo", "dev"])


def test_pipeline_vai_da_bronze_ate_a_gold(passos, capsys):
    assert rodar_pipeline() == 0
    assert passos == ["bronze", *TUDO]
    saida = capsys.readouterr().out
    assert "dim_uf" in saida and "ranking_expansao" in saida


def test_carga_incompleta_nao_chega_na_silver(passos, monkeypatch):
    def ingerir_tudo(*_):
        raise ErroIngestao("Carga incompleta")

    monkeypatch.setattr(backfill, "ingerir_tudo", ingerir_tudo)
    assert rodar_pipeline() == 1
    assert passos == []


def test_silver_reprovada_nao_chega_na_gold(passos, falha, capsys):
    falha.add(ANTES)
    assert rodar_pipeline() == 1
    assert passos == ["bronze", "silver", ANTES]
    assert "A gold não foi recarregada" in capsys.readouterr().err


def test_gold_reprovada_avisa_e_nao_mostra_o_resumo(passos, falha, capsys):
    falha.add(DEPOIS)
    assert executar.main(["--alvo", "dev"]) == 1
    assert passos == TUDO[:-1]
    assert "A gold já foi trocada" in capsys.readouterr().err


def test_transformacao_no_oficial_exige_confirmacao(passos, capsys):
    assert executar.main(["--alvo", "oficial"]) == 1
    assert passos == []
    assert "--confirmar-oficial" in capsys.readouterr().err
