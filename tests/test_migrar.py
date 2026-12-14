"""Testes das migrations: ordem, checksum, trava do oficial e cargas fixas iguais ao PRD. Sem banco."""

import re
from unittest.mock import MagicMock

import pytest

from src.banco import migrar
from src.comum import config, db
from src.comum.config import RAIZ, ErroConfiguracao


@pytest.fixture
def pasta(tmp_path):
    (tmp_path / "migracoes").mkdir()
    (tmp_path / "repetiveis").mkdir()
    (tmp_path / "migracoes" / "V010__depois.sql").write_text("select 10;\n", encoding="utf-8")
    (tmp_path / "migracoes" / "V002__antes.sql").write_text("select 2;\n", encoding="utf-8")
    (tmp_path / "repetiveis" / "R01__view.sql").write_text("select 1;\n", encoding="utf-8")
    return tmp_path


def nomes(migrations) -> list[str]:
    return [m.arquivo for m in migrations]


def como_aplicadas(migrations) -> dict[str, str]:
    return {m.arquivo: m.checksum for m in migrations}


def test_ordem_versionadas_por_numero_e_depois_repetiveis(pasta):
    assert nomes(migrar.listar_migrations(pasta)) == ["V002__antes.sql", "V010__depois.sql", "R01__view.sql"]


def test_banco_novo_aplica_tudo_e_a_segunda_vez_nada(pasta):
    migrations = migrar.listar_migrations(pasta)
    assert migrar.planejar(migrations, {}) == migrations
    assert migrar.planejar(migrations, como_aplicadas(migrations)) == []


def test_versionada_editada_depois_de_aplicada_para_com_erro(pasta):
    aplicadas = como_aplicadas(migrar.listar_migrations(pasta))
    (pasta / "migracoes" / "V002__antes.sql").write_text("select 22;\n", encoding="utf-8")
    with pytest.raises(ErroConfiguracao, match="Checksum diferente: V002__antes.sql"):
        migrar.planejar(migrar.listar_migrations(pasta), aplicadas)


def test_versionada_que_sumiu_da_pasta_para_com_erro(pasta):
    aplicadas = como_aplicadas(migrar.listar_migrations(pasta))
    (pasta / "migracoes" / "V010__depois.sql").unlink()
    with pytest.raises(ErroConfiguracao, match="V010__depois.sql"):
        migrar.planejar(migrar.listar_migrations(pasta), aplicadas)


def test_repetivel_reaplica_quando_muda_ou_quando_forcada(pasta):
    migrations = migrar.listar_migrations(pasta)
    aplicadas = como_aplicadas(migrations)
    assert nomes(migrar.planejar(migrations, aplicadas, forcar_repetiveis=True)) == ["R01__view.sql"]
    (pasta / "repetiveis" / "R01__view.sql").write_text("select 11;\n", encoding="utf-8")
    assert nomes(migrar.planejar(migrar.listar_migrations(pasta), aplicadas)) == ["R01__view.sql"]


def test_checksum_igual_no_windows_e_no_linux(pasta):
    arquivo = pasta / "migracoes" / "V002__antes.sql"
    arquivo.write_bytes(b"select 1;\nselect 2;\n")
    com_lf = migrar.listar_migrations(pasta)[0].checksum
    arquivo.write_bytes(b"select 1;\r\nselect 2;\r\n")
    assert migrar.listar_migrations(pasta)[0].checksum == com_lf


@pytest.mark.parametrize("nome", ["V3_sem_dois_tracos.sql", "R05__pasta_errada.sql", "V0002__repetida.sql"])
def test_nome_invalido_ou_numero_repetido_da_erro(pasta, nome):
    (pasta / "migracoes" / nome).write_text("select 1;", encoding="utf-8")
    with pytest.raises(ErroConfiguracao):
        migrar.listar_migrations(pasta)


def test_registro_vai_na_mesma_transacao_do_arquivo(pasta):
    engine = MagicMock()
    conexao = engine.begin.return_value.__enter__.return_value
    migration = migrar.listar_migrations(pasta)[0]
    migrar.aplicar(engine, migration)
    engine.begin.assert_called_once()
    conexao.exec_driver_sql.assert_called_once_with(migration.sql, execution_options={"no_parameters": True})
    assert conexao.execute.call_args.args[1]["checksum"] == migration.checksum


def test_oficial_sem_confirmacao_nem_abre_conexao(monkeypatch, capsys):
    criar_engine = MagicMock()
    monkeypatch.setattr(config, "carregar_env", lambda: None)
    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", criar_engine)
    assert migrar.main(["--alvo", "oficial"]) == 1
    assert "--confirmar-oficial" in capsys.readouterr().err
    criar_engine.assert_not_called()


def test_status_nao_grava_nada(monkeypatch, capsys, pasta):
    monkeypatch.setattr(config, "carregar_env", lambda: None)
    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", MagicMock())
    consultas = []
    monkeypatch.setattr(db, "executar_sql", lambda _, sql, *p: consultas.append(sql) or [{"tabela": None}])
    monkeypatch.setattr(db, "executar_script", MagicMock(side_effect=AssertionError("gravou")))
    assert migrar.main(["--alvo", "oficial", "--status", "--pasta", str(pasta)]) == 0
    assert "Falta aplicar: 3" in capsys.readouterr().out
    assert all(sql.lstrip().startswith("select") for sql in consultas)


# --- os arquivos de verdade -----------------------------------------------------------------------


def sql_de(arquivo: str) -> str:
    return next(m.sql for m in migrar.listar_migrations() if m.arquivo == arquivo)


def test_migrations_nao_apagam_tabela_nem_a_bronze():
    for migration in migrar.listar_migrations():
        sem_comentarios = re.sub(r"--.*", "", migration.sql)
        proibido = r"\bdrop\s+(table|schema)\b|\b(truncate(\s+table)?|delete\s+from|update)\s+bronze\."
        assert not re.search(proibido, sem_comentarios, re.IGNORECASE), migration.arquivo


def test_pesos_e_penalidade_iguais_aos_do_prd():
    prd = (RAIZ / "prd.md").read_text(encoding="utf-8")
    sql = sql_de("R12__gold_seeds.sql")
    ordem = ["crescimento", "envelhecimento", "renda", "densidade", "escala"]
    rotulos = {
        "proximidade": r"\*\*Proximidade \(oficial\)\*\*",
        "pesos_iguais": "Pesos iguais",
        "premium": r"Premium \(renda\)",
    }
    pesos = {(p, i): float(v) for p, i, v in re.findall(r"\('(\w+)',\s+'(\w+)',\s+(0\.\d+)\)", sql)}
    assert len(pesos) == 15
    for perfil, rotulo in rotulos.items():
        linha = re.search(rf"^\| {rotulo} \|((?: \d+ \|){{5}})", prd, re.MULTILINE)
        do_prd = [int(n) / 100 for n in re.findall(r"\d+", linha[1])]
        assert [pesos[perfil, item] for item in ordem] == do_prd

    assert "multiplicada por 0,90" in prd
    penalidade = sql[sql.index("('penalidade_diluicao'") :]
    assert re.search(r"null, null, 0\.10, 'PN-02'", penalidade)
    assert re.search(r"50000, 500000, null", sql)


def test_regiao_do_cliente_e_aviso_iguais_aos_do_prd():
    prd = (RAIZ / "prd.md").read_text(encoding="utf-8")
    sql = sql_de("R12__gold_seeds.sql")
    regiao = re.search(r"'filtro_regiao_cliente' then '([^']+)'", sql)[1]
    assert f"**{regiao}** ficam **excluídos**" in prd
    limite = re.search(r"\('aviso_pib_atipico'.*?null, (\d+), null, 'PN-02'", sql, re.DOTALL)[1]
    assert f"acima de **{limite} vezes a mediana**" in prd


def test_capitais_iguais_as_do_spec():
    spec = (RAIZ / "spec.md").read_text(encoding="utf-8")
    do_spec = re.findall(r"\d{7}", spec[spec.index("**Capitais (seed fixo") :].split("\n### ")[0])
    sql = sql_de("R11__silver_seeds.sql")
    do_sql = re.findall(r"\b\d{7}\b", sql[sql.index("vw_capitais") :])
    assert len(set(do_sql)) == 27
    assert do_sql == do_spec
