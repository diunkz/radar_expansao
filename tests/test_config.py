"""Testes da configuração por alvo (src/comum). Usam valores falsos: nunca abrem o .env nem o banco."""

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from src.comum import config, db, testar_conexao

SENHA = "s@nh#a:/ %1"


@pytest.fixture(autouse=True)
def ambiente_falso(monkeypatch):
    monkeypatch.setattr(config, "carregar_env", lambda: None)
    for nome in ("SUPABASE_ALVO", "DB_PORTA", "DB_NOME"):
        monkeypatch.delenv(nome, raising=False)
    for prefixo in ("DEV", "OFICIAL"):
        for parte in ("PROJECT_REF", "POOLER_HOST", "DB_PASSWORD"):
            monkeypatch.delenv(f"{prefixo}_{parte}", raising=False)
    monkeypatch.setenv("DEV_PROJECT_REF", "abcdefghijklmnopqrst")
    monkeypatch.setenv("DEV_POOLER_HOST", "pooler.exemplo.com")
    monkeypatch.setenv("DEV_DB_PASSWORD", SENHA)


def test_alvo_segue_a_prioridade_argumento_ambiente_padrao(monkeypatch):
    assert config.obter_alvo() == "dev"
    monkeypatch.setenv("SUPABASE_ALVO", "oficial")
    assert config.obter_alvo() == "oficial"
    assert config.obter_alvo("dev") == "dev"


def test_alvo_desconhecido_da_erro(monkeypatch):
    monkeypatch.setenv("SUPABASE_ALVO", "producao")
    with pytest.raises(config.ErroConfiguracao, match="producao"):
        config.obter_alvo()


def test_url_codifica_a_senha_e_usa_o_pooler_com_ssl():
    texto = config.url_banco("dev")
    assert "s%40nh%23a" in texto
    assert SENHA not in texto
    url = make_url(texto)
    assert url.password == SENHA
    assert url.drivername == "postgresql+psycopg2"
    assert url.username == "postgres.abcdefghijklmnopqrst"
    assert (url.host, url.port, url.database) == ("pooler.exemplo.com", 5432, "postgres")
    assert url.query["sslmode"] == "require"


def test_variaveis_que_faltam_aparecem_todas_no_erro(monkeypatch):
    monkeypatch.setenv("OFICIAL_PROJECT_REF", "   ")
    with pytest.raises(config.ErroConfiguracao) as erro:
        config.url_banco("oficial")
    for nome in ("OFICIAL_PROJECT_REF", "OFICIAL_POOLER_HOST", "OFICIAL_DB_PASSWORD"):
        assert nome in str(erro.value)


@pytest.mark.parametrize(
    ("variavel", "valor"),
    [
        ("DEV_POOLER_HOST", "pooler.exemplo.com:5432"),
        ("DEV_POOLER_HOST", "https://pooler.exemplo.com"),
        ("DEV_POOLER_HOST", "pooler.exemplo.com/"),
        ("DEV_POOLER_HOST", "postgres.ref@pooler.exemplo.com"),
        ("DEV_PROJECT_REF", "https://ref.exemplo.com"),
        ("DB_PORTA", "porta"),
    ],
)
def test_valor_colado_errado_da_erro_claro_sem_repetir_o_valor(monkeypatch, capsys, variavel, valor):
    monkeypatch.setenv(variavel, valor)
    assert testar_conexao.main([]) == 1
    saida = capsys.readouterr()
    assert variavel in saida.err
    assert valor not in saida.out + saida.err


def test_descricao_do_alvo_mascara_o_ref():
    descricao = config.descrever_alvo("dev")
    assert descricao == "ALVO: dev (ref ab…st)"
    assert SENHA not in descricao


def test_oficial_exige_confirmacao():
    db.exigir_confirmacao("dev", confirmado=False)
    db.exigir_confirmacao("oficial", confirmado=True)
    with pytest.raises(config.ErroConfiguracao, match="--confirmar-oficial"):
        db.exigir_confirmacao("oficial", confirmado=False)


def test_testar_conexao_sem_configuracao_explica_e_sai_com_erro(capsys):
    assert testar_conexao.main(["--alvo", "oficial"]) == 1
    saida = capsys.readouterr()
    assert "OFICIAL_POOLER_HOST" in saida.out + saida.err


def test_erro_de_conexao_sai_sem_segredo(monkeypatch, capsys):
    def falhar(*_):
        original = Exception(
            f'connection to server at "pooler.exemplo.com" (203.0.113.7), port 5432 failed; '
            f'"pooler.exemplo.com" (2001:db8::1): senha {SENHA} '
            'do usuario "postgres.abcdefghijklmnopqrst" recusada'
        )
        raise OperationalError("select version()", {}, original)

    monkeypatch.setattr(db, "executar_sql", falhar)
    assert testar_conexao.main([]) == 1
    saida = capsys.readouterr()
    texto = saida.out + saida.err
    assert "recusada" in texto
    for segredo in (SENHA, "abcdefghijklmnopqrst", "pooler.exemplo.com", "203.0.113.7", "2001:db8::1"):
        assert segredo not in texto


def test_argumento_alvo_vence_o_ambiente_no_script(monkeypatch, capsys):
    monkeypatch.setenv("SUPABASE_ALVO", "oficial")
    monkeypatch.setattr(db, "executar_sql", lambda *_: [{"versao": "PostgreSQL de teste"}])
    assert testar_conexao.main(["--alvo", "dev"]) == 0
    assert "ALVO: dev" in capsys.readouterr().out
