"""Testes das checagens de qualidade com dados falsos: dado ruim vira FALHA, nunca traceback."""

from datetime import date
from decimal import Decimal

import pytest

from src.comum import db
from src.transformacao import validacoes


def metodologia(**mudanca) -> list[dict]:
    linhas = [
        {"perfil": perfil, "soma_pesos": Decimal("1.00"), "penalidades": 1, "fator": Decimal("0.10")}
        for perfil in ("pesos_iguais", "premium", "proximidade")
    ]
    linhas[0].update(mudanca)
    return linhas


@pytest.mark.parametrize(
    ("linhas", "passa"),
    [
        (metodologia(), True),
        (metodologia(soma_pesos=Decimal("0.95")), False),
        (metodologia(soma_pesos=None), False),
        (metodologia(fator=None), False),
        (metodologia(fator=Decimal("0.5")), False),
        (metodologia(penalidades=0, fator=None), False),
        (metodologia()[:2], False),
        ([], False),
    ],
)
def test_q5(monkeypatch, linhas, passa):
    monkeypatch.setattr(db, "executar_sql", lambda *_: linhas)
    assert validacoes.checar_q5(None).passou is passa


@pytest.fixture
def banco(monkeypatch):
    """Define o que a próxima consulta devolve."""
    return lambda linhas: monkeypatch.setattr(db, "executar_sql", lambda *_: linhas)


@pytest.mark.parametrize(
    ("na_silver", "na_api", "passa"), [(5571, 5571, True), (5570, 5571, False), (0, None, False)]
)
def test_q1(banco, na_silver, na_api, passa):
    banco([{"na_silver": na_silver, "na_api": na_api}])
    assert validacoes.checar_q1(None).passou is passa


@pytest.mark.parametrize(
    ("checar", "municipios", "passa"),
    [
        (validacoes.checar_q2, 5570, True),
        (validacoes.checar_q2, 5569, False),
        (validacoes.checar_q3, 5569, True),
        (validacoes.checar_q3, 5568, False),
    ],
)
def test_q2_e_q3(banco, checar, municipios, passa):
    banco([{"ano": 2026, "municipios": municipios}])
    assert checar(None).passou is passa
    banco([])
    assert not checar(None).passou


@pytest.mark.parametrize(("repetidas", "passa"), [(0, True), (2, False)])
def test_q8(banco, repetidas, passa):
    banco([{"tabela": "municipal", "repetidas": 0}, {"tabela": "macro", "repetidas": repetidas}])
    assert validacoes.checar_q8(None).passou is passa


@pytest.mark.parametrize(
    ("ultima", "futuras", "passa"),
    [(date(2026, 12, 13), 0, True), (date(2026, 12, 14), 1, False), (None, 0, False)],
)
def test_q10(banco, ultima, futuras, passa):
    banco([{"ultima": ultima, "futuras": futuras}])
    assert validacoes.checar_q10(None).passou is passa


def anos(**mudanca) -> list[dict]:
    """PIB e população de 2018 a 2020, completos; `mudanca` altera o PIB de 2019."""
    linhas = [
        {"indicador_id": indicador, "ano": ano, "municipios": 5570, "com_valor": 5560}
        for indicador in ("pib_mil_reais", "populacao_estimada")
        for ano in (2018, 2019, 2020)
    ]
    linhas[1].update(mudanca)
    return linhas


@pytest.mark.parametrize(
    ("linhas", "detalhe"),
    [
        (anos(), None),
        (anos(municipios=4925), "pib_mil_reais 2019: 4925 municípios"),  # faltou SP
        (anos(com_valor=0), "pib_mil_reais 2019: 0 com valor"),  # o formato mudou e tudo virou nulo
        (anos()[:1] + anos()[2:], "pib_mil_reais: falta 2019"),
        (anos()[3:], "falta população ou PIB"),
        ([], "falta população ou PIB"),
    ],
)
def test_q16(banco, linhas, detalhe):
    banco(linhas)
    resultado = validacoes.checar_q16(None)
    assert resultado.passou is (detalhe is None)
    assert detalhe is None or detalhe in resultado.detalhe


def test_q16_aceita_os_anos_em_que_o_ibge_nao_publicou_estimativa(banco):
    linhas = [linha for linha in anos() if linha["indicador_id"] == "pib_mil_reais"]
    linhas += [
        {"indicador_id": "populacao_estimada", "ano": ano, "municipios": 5571, "com_valor": 5570}
        for ano in (2020, 2021, 2024, 2025)
    ]
    banco(linhas)
    assert validacoes.checar_q16(None).passou
    banco([linha for linha in linhas if linha["ano"] != 2021])
    assert "populacao_estimada: falta 2021" in validacoes.checar_q16(None).detalhe


def test_uma_checagem_que_falha_faz_o_comando_devolver_1(monkeypatch, capsys):
    bom = validacoes.Resultado("QA", "boa", True, "")
    ruim = validacoes.Resultado("QB", "ruim", False, "faltou")
    monkeypatch.setattr(validacoes, "CHECAGENS", [lambda _: bom])
    assert validacoes.validar(None) == 0
    monkeypatch.setattr(validacoes, "CHECAGENS", [lambda _: bom, lambda _: ruim])
    assert validacoes.validar(None) == 1
    assert "FALHA QB" in capsys.readouterr().out
