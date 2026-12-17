"""Abre o dashboard com o usuário só de leitura (.streamlit/secrets.toml)."""

import os
from pathlib import Path
from unittest import mock

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture
def app():
    if not (RAIZ / ".streamlit" / "secrets.toml").exists():
        pytest.skip(".streamlit/secrets.toml não existe")
    # O Streamlit copia os segredos para o ambiente; sem isto, os outros testes herdariam
    # o usuário só de leitura.
    with mock.patch.dict(os.environ):
        caminho = str(RAIZ / "src" / "app" / "app.py")
        pagina = AppTest.from_file(caminho, default_timeout=60).run()
        assert not pagina.exception
        assert not pagina.error
        yield pagina


def test_primeira_tela_tem_cinco_municipios_e_recomendacao(app):
    textos = [m.value for m in app.markdown]
    assert (
        sum(t.startswith(("**1º", "**2º", "**3º", "**4º", "**5º")) for t in textos) == 5
    )
    avisos = [a.value for a in (*app.warning, *app.success)]
    assert any("Esperar." in a or "Expandir agora." in a for a in avisos)


def test_filtros_de_regiao_e_estado(app):
    app.selectbox(key="regiao").set_value("Sudeste").run()
    assert app.selectbox(key="estado").options == ["Todos", "ES", "MG", "RJ", "SP"]
    app.selectbox(key="estado").set_value("MG").run()
    tabela = app.dataframe[0].value
    assert len(tabela) == 10
    assert set(tabela["estado_sigla"]) == {"MG"}
    assert not app.exception
