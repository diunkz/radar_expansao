from datetime import date, timedelta
from itertools import pairwise

import ingerir
import pytest
import requests


class Resposta:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text

    def json(self):
        return requests.models.complexjson.loads(self.text)


class Sessao:
    def __init__(self, resposta):
        self.resposta = resposta
        self.chamadas = 0

    def get(self, *args, **kwargs):
        self.chamadas += 1
        return self.resposta


@pytest.mark.parametrize(
    "resposta", [Resposta(503, "[]"), Resposta(200, "<html></html>")]
)
def test_buscar_tenta_tres_vezes_e_falha(monkeypatch, resposta):
    monkeypatch.setattr(ingerir.time, "sleep", lambda _: None)
    sessao = Sessao(resposta)
    with pytest.raises((requests.RequestException, ValueError)):
        ingerir.buscar(sessao, "http://exemplo")
    assert sessao.chamadas == 3


def test_buscar_devolve_o_texto_original():
    texto = '[{"valor": "5.3430"}]'
    assert ingerir.buscar(Sessao(Resposta(200, texto)), "http://exemplo")[0] == texto


def test_escolher_periodos_busca_so_os_maiores():
    assert ingerir.escolher_periodos(["2024", "2025", "2026"], "2025") == ["2026"]


def test_dividir_janelas_cobre_o_intervalo_sem_passar_de_10_anos():
    janelas = list(ingerir.dividir_janelas(date(2020, 1, 1), date(2041, 6, 1)))
    assert janelas[0][0] == date(2020, 1, 1)
    assert janelas[-1][1] == date(2041, 6, 1)
    assert all((ate - de).days < 3653 for de, ate in janelas)
    assert all(b[0] == a[1] + timedelta(days=1) for a, b in pairwise(janelas))
