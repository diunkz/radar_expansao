"""Testes das checagens de qualidade com dados falsos: dado ruim vira FALHA, nunca traceback."""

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
