"""Testes da ingestão do IBGE sem internet e sem banco: tentativas, plano B por UF, texto intacto e lote."""

import json
import re
from urllib.parse import unquote

import pytest
import requests
from urllib3.exceptions import ReadTimeoutError

from src.comum import config, db, log
from src.comum.config import RAIZ
from src.ingestao import backfill, bronze, requisicao
from src.ingestao.catalogo import AGREGADOS, UFS
from src.ingestao.cliente_ibge import ClienteIbge
from src.ingestao.requisicao import ClienteHttp, ErroIngestao, ErroServidor, ErroTemporario

# Espaços, acento e ordem das chaves de propósito: o texto tem que chegar igual à bronze.
PAYLOAD = '[ {"variavel":"População",  "id":"9324", "resultados":[{"valor":"..."}]} ]'


class SessaoFalsa:
    """Responde conforme a função `responder(url)`, que devolve (status, corpo) ou uma exceção."""

    def __init__(self, responder):
        self.responder, self.headers, self.urls = responder, {}, []

    def get(self, url, timeout):
        assert timeout == 60
        self.urls.append(url)
        resultado = self.responder(url)
        if isinstance(resultado, Exception):
            raise resultado
        resposta = requests.Response()
        resposta.status_code, corpo = resultado
        resposta._content = corpo.encode("utf-8")
        return resposta


@pytest.fixture(autouse=True)
def esperas(monkeypatch):
    """Sem .env e sem esperar de verdade; devolve a lista das esperas pedidas."""
    monkeypatch.setattr(config, "carregar_env", lambda: None)
    monkeypatch.setattr(requisicao, "carregar_env", lambda: None)
    monkeypatch.setattr(log, "carregar_env", lambda: None)
    for nome in ("IBGE_BASE_URL", "TIMEOUT_SEGUNDOS", "PAUSA_ENTRE_CHAMADAS", "USER_AGENT"):
        monkeypatch.delenv(nome, raising=False)
    pedidas = []
    monkeypatch.setattr(requisicao.time, "sleep", pedidas.append)
    return pedidas


def cliente_com(responder) -> tuple[ClienteIbge, SessaoFalsa]:
    sessao = SessaoFalsa(responder)
    return ClienteIbge(ClienteHttp(sessao)), sessao


# --- chamada HTTP ---------------------------------------------------------------------------------


def test_repete_ate_dar_certo_com_esperas_de_2_e_4_segundos(esperas):
    respostas = iter([(500, "{}"), requests.ReadTimeout(), (200, PAYLOAD)])
    cliente, sessao = cliente_com(lambda _: next(respostas))
    assert len(list(cliente.buscar_agregado("6579", "2026", "9324"))) == 1
    assert len(sessao.urls) == cliente.http.qtd_chamadas == 3
    assert [e for e in esperas if e != 0.5] == [2, 4]
    assert esperas.count(0.5) == 2  # pausa entre chamadas


def test_erro_4xx_nao_repete_nem_cai_para_uf():
    cliente, sessao = cliente_com(lambda _: (400, "pedido invalido"))
    with pytest.raises(ErroIngestao, match="HTTP 400"):
        list(cliente.buscar_agregado("6579", "2026", "9324"))
    assert len(sessao.urls) == 1


@pytest.mark.parametrize("falha", [requests.ConnectionError(), (429, ""), (200, "<html>manutencao</html>")])
def test_falha_de_rede_repete_mas_nao_vira_27_chamadas(falha):
    cliente, sessao = cliente_com(lambda _: falha)
    with pytest.raises(ErroTemporario):
        list(cliente.buscar_agregado("6579", "2026", "9324"))
    assert len(sessao.urls) == 3


def test_resposta_vazia_nao_vai_para_a_bronze():
    cliente, _ = cliente_com(lambda _: (200, "[]"))
    with pytest.raises(ErroIngestao, match="não tem dados"):
        list(cliente.buscar_agregado("6579", "2022", "9324"))


@pytest.mark.parametrize("corpo", ['{"statusCode":500,"message":"erro"}', "[]", "null"])
def test_json_que_nao_e_lista_com_dados_e_recusado_ate_em_localidades(corpo):
    cliente, _ = cliente_com(lambda _: (200, corpo))
    with pytest.raises(ErroIngestao, match="não tem dados"):
        cliente.buscar_localidades("municipios")
    with pytest.raises(ErroIngestao, match="não tem dados"):
        list(cliente.buscar_agregado("6579", "2026", "9324"))


@pytest.mark.parametrize("periodo", ["all", "-1", "2024|2026", "202611", "2026 ", ""])
def test_periodo_proibido_com_todos_os_municipios_nao_chama_a_api(periodo):
    cliente, sessao = cliente_com(lambda _: (200, PAYLOAD))
    with pytest.raises(ErroIngestao, match="Período inválido"):
        list(cliente.buscar_agregado("6579", periodo, "9324"))
    assert sessao.urls == []


def test_ipca_aceita_varios_meses_mas_nao_all():
    cliente, _ = cliente_com(lambda _: (200, PAYLOAD))
    assert len(list(cliente.buscar_agregado("7060", "202610|202611", "63", "N1[all]"))) == 1
    with pytest.raises(ErroIngestao, match="Período inválido"):
        list(cliente.buscar_agregado("7060", "all", "63", "N1[all]"))


# --- plano B por UF -------------------------------------------------------------------------------


def test_lote_cheio_com_erro_500_cai_para_uma_chamada_por_uf():
    cliente, sessao = cliente_com(lambda url: (500, "{}") if "N6[all]" in url else (200, PAYLOAD))
    respostas = list(cliente.buscar_agregado("6579", "2026", "9324"))
    assert [r.parametros["localidades"] for r in respostas] == [f"N6[N3[{uf}]]" for uf in UFS]
    assert len(sessao.urls) == 3 + 27


def test_uf_que_falha_nao_impede_as_outras_mas_o_erro_aparece():
    cliente, _ = cliente_com(
        lambda url: (500, "{}") if "N6[all]" in url or "N3[35]" in url else (200, PAYLOAD)
    )
    recebidas = []
    with pytest.raises(ErroIngestao, match="faltaram as UFs 35"):
        for resposta in cliente.buscar_agregado("6579", "2026", "9324"):
            recebidas.append(resposta)
    assert len(recebidas) == 26


def test_tempo_esgotado_no_meio_da_resposta_tambem_cai_para_uf():
    cortada = requests.ConnectionError(ReadTimeoutError(None, None, "Read timed out."))
    cliente, _ = cliente_com(lambda url: cortada if "N6[all]" in url else (200, PAYLOAD))
    assert len(list(cliente.buscar_agregado("4714", "2022", "93"))) == 27


def test_queda_de_rede_em_uma_uf_nao_impede_as_outras():
    def responder(url):
        if "N6[all]" in url:
            return 500, "{}"
        return requests.ConnectionError() if "N3[12]" in url else (200, PAYLOAD)

    cliente, _ = cliente_com(responder)
    recebidas = []
    with pytest.raises(ErroIngestao, match="faltaram as UFs 12"):
        for resposta in cliente.buscar_agregado("6579", "2026", "9324"):
            recebidas.append(resposta)
    assert len(recebidas) == 26


def test_api_fora_do_ar_para_depois_de_3_ufs_seguidas():
    cliente, sessao = cliente_com(lambda _: (500, "{}"))
    with pytest.raises(ErroIngestao, match="3 UFs seguidas"):
        list(cliente.buscar_agregado("6579", "2026", "9324"))
    assert len(sessao.urls) == 3 + 3 * 3


def test_lote_que_ja_e_por_uf_nao_tem_plano_b():
    cliente, sessao = cliente_com(lambda _: (500, "{}"))
    with pytest.raises(ErroServidor):
        list(cliente.buscar_agregado("9514", "2022", "93", "N6[N3[35]]"))
    assert len(sessao.urls) == 3


# --- o que é pedido e o que é guardado ------------------------------------------------------------


def test_resposta_guarda_o_texto_intacto_e_a_url_legivel():
    cliente, _ = cliente_com(lambda _: (200, PAYLOAD))
    item = AGREGADOS["7060"]
    (resposta,) = cliente.buscar_agregado(
        item.codigo, "202611", item.variaveis, item.localidades[0], item.classificacao
    )
    assert resposta.payload == PAYLOAD
    assert resposta.endpoint == "/api/v3/agregados/7060/periodos/202611/variaveis/63|2265"
    assert resposta.url == (
        "https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202611/variaveis/63|2265"
        "?localidades=N1[all]&classificacao=315[7169,7662]"
    )
    assert resposta.parametros == {
        "agregado": "7060",
        "variavel": "63|2265",
        "periodo": "202611",
        "localidades": "N1[all]",
        "classificacao": "315[7169,7662]",
    }
    # O requests codifica para a rede, mas o pedido é o mesmo.
    assert unquote(requests.Request("GET", resposta.url).prepare().url) == resposta.url


def test_localidades_e_periodos():
    cliente, sessao = cliente_com(lambda _: (200, '[{"id": "2026"}, {"id": "2024"}]'))
    municipios = cliente.buscar_localidades("municipios")
    assert municipios.url.endswith("/api/v1/localidades/municipios?view=nivelado")
    assert municipios.parametros == {"recurso": "municipios", "view": "nivelado"}
    assert cliente.buscar_localidades("regioes").url.endswith("/api/v1/localidades/regioes")
    assert cliente.buscar_periodos("6579") == ["2024", "2026"]
    assert sessao.urls[-1].endswith("/api/v3/agregados/6579/periodos")


def test_catalogo_igual_ao_spec():
    spec = (RAIZ / "spec.md").read_text(encoding="utf-8").replace("\\|", "|")
    assert len(set(UFS)) == 27
    for item in AGREGADOS.values():
        assert re.search(
            rf"/agregados/{item.codigo}/periodos/.+?/variaveis/{re.escape(item.variaveis)}`", spec
        )
        if item.classificacao:
            assert f"classificacao={item.classificacao}`" in spec
    assert len(AGREGADOS["9514"].localidades) == 27


# --- gravação e lote ------------------------------------------------------------------------------


@pytest.fixture
def banco_falso(monkeypatch):
    """Imita o `on conflict do nothing` da bronze e guarda os comandos recebidos."""
    comandos, guardadas = [], set()

    def executar_sql(_, sql, params):
        comandos.append((sql, params))
        if sql != bronze.INSERIR_RESPOSTA:
            return []
        chave = (params["url"], params["payload"])
        nova = chave not in guardadas
        guardadas.add(chave)
        return [{"id": len(guardadas)}] if nova else []

    monkeypatch.setattr(db, "executar_sql", executar_sql)
    return comandos


def test_ingestao_grava_uma_vez_e_fecha_o_lote_com_sucesso(banco_falso):
    for novas in (1, 0):
        cliente, _ = cliente_com(lambda _: (200, PAYLOAD))
        lote = backfill.ingerir_agregado(None, cliente, "6579", "2026")
        assert (lote.qtd_chamadas, lote.qtd_respostas_novas) == (1, novas)
        sql, params = banco_falso[-1]
        assert sql == bronze.FECHAR_LOTE
        assert (params["status"], params["qtd_respostas_novas"]) == ("sucesso", novas)

    gravado = next(params for sql, params in banco_falso if sql == bronze.INSERIR_RESPOSTA)
    assert gravado["payload"] == PAYLOAD
    assert json.loads(gravado["parametros"])["periodo"] == "2026"


def test_sql_de_gravacao_ignora_resposta_repetida():
    """O banco falso só imita a regra; aqui se garante que ela está no SQL de verdade."""
    assert "on conflict (url, payload_hash) do nothing" in bronze.INSERIR_RESPOSTA


def test_cada_lote_conta_so_as_proprias_chamadas(banco_falso):
    cliente, _ = cliente_com(lambda _: (200, PAYLOAD))
    lotes = [backfill.ingerir_agregado(None, cliente, "6579", ano) for ano in ("2025", "2026")]
    assert [lote.qtd_chamadas for lote in lotes] == [1, 1]


def test_falha_ao_fechar_o_lote_nao_esconde_o_erro_original(monkeypatch):
    def executar_sql(_, sql, params):
        if sql == bronze.FECHAR_LOTE:
            raise RuntimeError("banco fora")
        return []

    monkeypatch.setattr(db, "executar_sql", executar_sql)
    with pytest.raises(ErroIngestao, match="erro original"):
        with bronze.execucao(None, "manual"):
            raise ErroIngestao("erro original")


def test_mensagem_do_lote_vai_sem_a_senha(banco_falso, monkeypatch):
    monkeypatch.setenv("DEV_DB_PASSWORD", "segredo-de-teste")
    with pytest.raises(ErroIngestao):
        with bronze.execucao(None, "manual"):
            raise ErroIngestao("falhou com segredo-de-teste")
    assert "segredo-de-teste" not in banco_falso[-1][1]["mensagem"]


def test_falha_fecha_o_lote_como_erro_com_as_chamadas_feitas(banco_falso):
    cliente, _ = cliente_com(lambda _: (404, "nao achei"))
    with pytest.raises(ErroIngestao):
        backfill.ingerir_agregado(None, cliente, "6579", "1900")
    _, params = banco_falso[-1]
    assert params["status"] == "erro"
    assert "HTTP 404" in params["mensagem"]
    assert params["qtd_chamadas"] == 1


def test_oficial_sem_confirmacao_nao_chama_a_api_nem_o_banco(monkeypatch, capsys):
    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", lambda _: pytest.fail("abriu conexão"))
    monkeypatch.setattr(backfill, "ClienteIbge", lambda: pytest.fail("chamou a API"))
    assert backfill.main(["--agregado", "6579", "--periodo", "2026", "--alvo", "oficial"]) == 1
    assert "--confirmar-oficial" in capsys.readouterr().err
