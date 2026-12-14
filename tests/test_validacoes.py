"""Testes das checagens de qualidade com dados falsos: dado ruim vira FALHA, nunca traceback."""

from datetime import date
from decimal import Decimal

import pytest

from src.comum import db
from src.transformacao import validacoes


def metodologia(**mudanca) -> list[dict]:
    linhas = [
        {
            "perfil": perfil,
            "soma_pesos": Decimal("1.00"),
            "penalidades": 1,
            "fator": Decimal("0.10"),
            "criterios": 5,
            "faixas": 1,
            "avisos": 1,
            "recomendacoes": 4,
            "na_regiao": 39,
        }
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
        (metodologia(criterios=4), False),
        (metodologia(faixas=0), False),
        (metodologia(avisos=0), False),
        (metodologia(recomendacoes=3), False),
        (metodologia(na_regiao=38), False),  # a lista de regiões do IBGE veio incompleta
        (metodologia(na_regiao=1), False),  # só a capital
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
    ("na_silver", "na_api", "regioes_erradas", "passa"),
    [(5571, 5571, 0, True), (5570, 5571, 1, False), (0, 0, 0, False), (5571, 5571, 1, False)],
)
def test_q1(banco, na_silver, na_api, regioes_erradas, passa):
    banco([{"na_silver": na_silver, "na_api": na_api, "regioes_erradas": regioes_erradas}])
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


CENSO = [
    {"indicador_id": indicador, "ano": 2022, "municipios": 5570, "com_valor": 5570}
    for indicador in validacoes.INDICADORES_DO_CENSO
]


def anos(**mudanca) -> list[dict]:
    """PIB e população de 2018 a 2020, completos; `mudanca` altera o PIB de 2019."""
    linhas = [
        {"indicador_id": indicador, "ano": ano, "municipios": 5570, "com_valor": 5560}
        for indicador in ("pib_mil_reais", "populacao_estimada")
        for ano in (2018, 2019, 2020)
    ]
    linhas[1].update(mudanca)
    return linhas + CENSO


@pytest.mark.parametrize(
    ("linhas", "detalhe"),
    [
        (anos(), None),
        (anos(municipios=4925), "pib_mil_reais 2019: 4925 municípios"),  # faltou SP
        (anos(com_valor=0), "pib_mil_reais 2019: 0 com valor"),  # o formato mudou e tudo virou nulo
        (anos()[:1] + anos()[2:], "pib_mil_reais: falta 2019"),
        (anos()[3:], "falta população ou PIB"),
        (anos()[:-1], "renda_mensal_por_pessoa_censo: 0 com valor"),
        (
            anos()[:-1] + [CENSO[-1] | {"com_valor": 5500}],
            "renda_mensal_por_pessoa_censo: 5500 com valor",
        ),  # faltou uma UF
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
    linhas += CENSO
    banco(linhas)
    assert validacoes.checar_q16(None).passou
    banco([linha for linha in linhas if linha["ano"] != 2021])
    assert "populacao_estimada: falta 2021" in validacoes.checar_q16(None).detalhe


def test_q4(banco):
    certo = {"elegiveis": 99, "sem_dados": 1, "proibidas": 0, "na_regiao": 38}
    banco([certo])
    assert validacoes.checar_q4(None).passou
    for erro in ({"elegiveis": 98, "sem_dados": 2}, {"elegiveis": 0, "sem_dados": 0}, {"proibidas": 1}):
        banco([certo | erro])
        assert not validacoes.checar_q4(None).passou
    banco([certo | {"na_regiao": 0}])  # o filtro não achou ninguém
    assert not validacoes.checar_q4(None).passou


CERTO = {
    validacoes.checar_q6: {
        "minimo": Decimal("2.7"),
        "maximo": Decimal("40"),
        "nulos": 0,
        "brasil": Decimal("15.8"),
        "renda_brasil": Decimal("1639"),
    },
    validacoes.checar_q7: {"minimo": Decimal("9.7"), "maximo": Decimal("86.4"), "nulos": 0, "sobrando": 0},
    validacoes.checar_q9: {
        "meses": 84,
        "faltando": 0,
        "sem_dado": 0,
        "contas_erradas": 0,
        "semaforo": date(2026, 10, 1),
        "mes_atual": date(2026, 12, 1),
    },
    validacoes.checar_q12: {"com_censo": 5570, "ruins": 0},
    validacoes.checar_q13: {"minimo": 27.31, "maximo": 27.31, "nulos": 0, "oficial": 27.32},
    validacoes.checar_q14: {
        "elegiveis": 634,
        "com_alerta": 103,
        "bases_erradas": 0,
        "finais_erradas": 0,
        "fora_de_ordem": 0,
        "alertas_errados": 0,
        "avisos_errados": 0,
        "outra_versao": 0,
        "posicoes_erradas": 0,
    },
    validacoes.checar_q17: {
        "lojas": 5,
        "recomendadas": 5,
        "inelegiveis": 0,
        "fora_de_ordem": 0,
        "regioes_repetidas": 0,
        "puladas_sem_motivo": 0,
        "regioes_divergentes": 0,
        "por_regiao": 1,
        "ritmos_errados": 0,
        "agora": 2,
    },
}


@pytest.mark.parametrize("checar", CERTO)
def test_gold_certa_passa(banco, checar):
    banco([CERTO[checar]])
    assert checar(None).passou


@pytest.mark.parametrize(
    ("checar", "mudanca"),
    [
        (validacoes.checar_q6, {"maximo": Decimal("100.1")}),
        (validacoes.checar_q6, {"nulos": 1}),
        (validacoes.checar_q6, {"minimo": None, "maximo": None}),
        (validacoes.checar_q7, {"maximo": Decimal("100.1")}),
        (validacoes.checar_q7, {"nulos": 1}),
        (validacoes.checar_q7, {"sobrando": 1}),
        (validacoes.checar_q7, {"minimo": None, "maximo": None}),
        (validacoes.checar_q6, {"brasil": Decimal("8.0")}),
        (validacoes.checar_q6, {"renda_brasil": Decimal("1046")}),  # mediana no lugar da média
        (validacoes.checar_q6, {"renda_brasil": Decimal("1678")}),  # só homens
        (validacoes.checar_q6, {"renda_brasil": Decimal("1603")}),  # só mulheres
        (validacoes.checar_q6, {"renda_brasil": None}),
        (validacoes.checar_q9, {"faltando": 1}),
        (validacoes.checar_q9, {"sem_dado": 1}),
        (validacoes.checar_q9, {"contas_erradas": 1}),
        (validacoes.checar_q9, {"semaforo": date(2026, 9, 1)}),
        (validacoes.checar_q9, {"semaforo": None}),
        (validacoes.checar_q12, {"ruins": 1}),
        (validacoes.checar_q12, {"com_censo": 5569}),
        (validacoes.checar_q13, {"maximo": 27.4}),
        (validacoes.checar_q13, {"nulos": 1}),
        (validacoes.checar_q13, {"oficial": 27.5}),
        (validacoes.checar_q13, {"oficial": None}),
        (validacoes.checar_q13, {"minimo": None, "maximo": None}),
        (validacoes.checar_q14, {"bases_erradas": 1}),
        (validacoes.checar_q14, {"finais_erradas": 1}),
        (validacoes.checar_q14, {"fora_de_ordem": 1}),
        (validacoes.checar_q14, {"alertas_errados": 1}),
        (validacoes.checar_q14, {"avisos_errados": 1}),
        (validacoes.checar_q14, {"outra_versao": 1}),
        (validacoes.checar_q14, {"elegiveis": 0}),
        (validacoes.checar_q14, {"posicoes_erradas": 1}),
        (validacoes.checar_q17, {"regioes_divergentes": 1}),
        (validacoes.checar_q17, {"ritmos_errados": 1}),
        (validacoes.checar_q17, {"recomendadas": 4}),
        (validacoes.checar_q17, {"lojas": None, "recomendadas": 0}),
        (validacoes.checar_q17, {"inelegiveis": 1}),
        (validacoes.checar_q17, {"fora_de_ordem": 1}),
        (validacoes.checar_q17, {"regioes_repetidas": 1}),
        (validacoes.checar_q17, {"puladas_sem_motivo": 1}),
    ],
)
def test_gold_errada_falha(banco, checar, mudanca):
    banco([CERTO[checar] | mudanca])
    assert not checar(None).passou


@pytest.mark.parametrize(
    ("pct", "trocas", "revisar"),
    [(16.2, 2, False), (5, 3, False), (4.9, 0, True), (60.1, 0, True), (16.2, 4, True), (None, 0, True)],
)
def test_q15_so_avisa(banco, pct, trocas, revisar):
    banco([{"pct_alerta": pct, "trocas": trocas}])
    resultado = validacoes.checar_q15(None)
    assert resultado.passou
    assert ("REVISAR" in resultado.detalhe) is revisar


def test_uma_checagem_que_falha_faz_o_comando_devolver_1(capsys):
    bom = validacoes.Resultado("QA", "boa", True, "")
    ruim = validacoes.Resultado("QB", "ruim", False, "faltou")
    assert validacoes.validar(None, [lambda _: bom]) == 0
    assert validacoes.validar(None, [lambda _: bom, lambda _: ruim]) == 1
    assert "FALHA QB" in capsys.readouterr().out
