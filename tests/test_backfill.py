"""Testes do cliente do Banco Central e da carga completa, sem internet e sem banco."""

import json
import re
from datetime import date

import pytest
import requests
from sqlalchemy.exc import OperationalError

from src import pipeline
from src.comum import config, db, log
from src.comum.config import RAIZ
from src.ingestao import backfill, bronze, requisicao
from src.ingestao.catalogo import AGREGADOS, SERIES_BCB
from src.ingestao.cliente_bcb import ClienteBcb
from src.ingestao.requisicao import ClienteHttp, ErroIngestao, ErroSemDados, ErroServidor

HOJE = date(2026, 12, 13)
SELIC = '[{"data":"01/01/2020","valor":"4.50"}]'
SEM_DADOS = '{"erro":{"statusCode":404,"detail":"SGSNegocioException: Value(s) not found"}}'
MESES = [f"{ano}{mes:02d}" for ano in range(2020, 2027) for mes in range(1, 13)][:-1]  # até 202611
PERIODOS = {
    "6579": [str(ano) for ano in range(2001, 2027) if ano not in (2007, 2010, 2022, 2023)],
    "5938": [str(ano) for ano in range(2002, 2024)],
    "4714": ["2022"],
    "9514": ["2022"],
    "10295": ["2022"],
    "7060": MESES,
}
TOTAL_DE_RESPOSTAS = 4 + 22 + 22 + 1 + 27 + 1 + 7 + 14


class SessaoFalsa:
    """Responde como as duas APIs; `falha(url)` pode devolver (status, corpo) no lugar da resposta boa."""

    def __init__(self, falha=lambda _: None):
        self.falha, self.headers, self.urls = falha, {}, []

    def get(self, url, timeout):
        self.urls.append(url)
        resposta = requests.Response()
        resposta.status_code, corpo = self.falha(url) or (200, self._corpo(url))
        resposta._content = corpo.encode("latin-1")
        return resposta

    @staticmethod
    def _corpo(url):
        if achado := re.search(r"/agregados/(\d+)/periodos$", url):
            return json.dumps([{"id": periodo} for periodo in PERIODOS[achado[1]]])
        return '[{"id":"1"}]'


@pytest.fixture(autouse=True)
def sem_ambiente(monkeypatch):
    monkeypatch.setattr(config, "carregar_env", lambda: None)
    monkeypatch.setattr(requisicao, "carregar_env", lambda: None)
    monkeypatch.setattr(log, "carregar_env", lambda: None)
    for nome in ("IBGE_BASE_URL", "BCB_BASE_URL", "TIMEOUT_SEGUNDOS", "PAUSA_ENTRE_CHAMADAS", "USER_AGENT"):
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setattr(requisicao.time, "sleep", lambda _: None)


@pytest.fixture
def banco_falso(monkeypatch):
    """Guarda o que iria para o banco, ignorando URL e conteúdo repetidos como a bronze faz."""
    banco = {"respostas": {}, "fechamentos": []}

    def executar_sql(_, sql, params):
        if sql == bronze.FECHAR_LOTE:
            banco["fechamentos"].append(params)
        if sql != bronze.INSERIR_RESPOSTA:
            return []
        chave = (params["url"], params["payload"])
        nova = chave not in banco["respostas"]
        banco["respostas"].setdefault(chave, params)
        return [{"id": 1}] if nova else []

    monkeypatch.setattr(db, "executar_sql", executar_sql)
    return banco


def carregar(falha=lambda _: None, hoje=HOJE):
    sessao = SessaoFalsa(falha)
    return backfill.ingerir_tudo(None, ClienteHttp(sessao), hoje), sessao


# --- cliente do Banco Central ---------------------------------------------------------------------


def buscar(corpo, status=200, inicio=date(2020, 1, 1), fim=date(2020, 12, 31)):
    sessao = SessaoFalsa(lambda _: (status, corpo))
    return ClienteBcb(ClienteHttp(sessao)).buscar_serie("432", inicio, fim), sessao


def test_bcb_pede_datas_no_formato_brasileiro_e_guarda_o_texto_intacto():
    resposta, _ = buscar(SELIC)
    assert resposta.fonte == "BCB"
    assert resposta.endpoint == "/dados/serie/bcdata.sgs.432/dados"
    assert resposta.url == (
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados"
        "?formato=json&dataInicial=01/01/2020&dataFinal=31/12/2020"
    )
    assert resposta.parametros == {"serie": "432", "dataInicial": "01/01/2020", "dataFinal": "31/12/2020"}
    assert resposta.payload == SELIC


def test_bcb_erro_406_mostra_a_mensagem_da_api_com_acento():
    with pytest.raises(ErroIngestao, match="HTTP 406.*no máximo, 10 anos"):
        buscar('{"error":"janela de consulta de, no máximo, 10 anos"}', 406)


def test_bcb_separa_janela_sem_dados_de_serie_inexistente():
    with pytest.raises(ErroSemDados):
        buscar(SEM_DADOS, 404)
    with pytest.raises(ErroIngestao) as erro:
        buscar("A serie nao existe!", 404)
    assert not isinstance(erro.value, ErroSemDados)


def test_bcb_data_invertida_nao_chama_a_api():
    sessao = SessaoFalsa()
    with pytest.raises(ErroIngestao, match="Datas invertidas"):
        ClienteBcb(ClienteHttp(sessao)).buscar_serie("432", date(2021, 1, 1), date(2020, 1, 1))
    assert sessao.urls == []


def test_series_do_catalogo_iguais_ao_spec():
    spec = (RAIZ / "spec.md").read_text(encoding="utf-8")
    assert set(SERIES_BCB) == set(re.findall(r"`/dados/serie/bcdata\.sgs\.(\d+)/dados`", spec))


def test_tabelas_do_catalogo_iguais_ao_spec():
    """Uma variável ou categoria trocada traria 5.570 valores errados com cara de certos."""
    secao = (RAIZ / "spec.md").read_text(encoding="utf-8").split("### 3.1 IBGE")[1].split("### 3.2")[0]
    secao = secao.replace("\\|", "|")
    no_spec = {
        codigo: (variaveis, set(re.findall(r"classificacao=([^`]+)`", resto)))
        for codigo, variaveis, resto in re.findall(
            r"/agregados/(\d+)/periodos/[^/]+/variaveis/([\d|]+)`(.*)", secao
        )
    }
    assert no_spec == {
        x.codigo: (x.variaveis, {x.classificacao} if x.classificacao else set()) for x in AGREGADOS.values()
    }


# --- carga completa -------------------------------------------------------------------------------


def test_carga_completa_pede_tudo_uma_vez_e_repetir_nao_duplica(banco_falso):
    lote, sessao = carregar()
    assert lote.qtd_respostas_novas == len(banco_falso["respostas"]) == TOTAL_DE_RESPOSTAS == 98
    assert lote.qtd_chamadas == len(sessao.urls) == len(set(sessao.urls)) == 98 + len(AGREGADOS)
    assert not any(url.endswith("/periodos") for url, _ in banco_falso["respostas"])
    assert not any("periodos/all" in url for url in sessao.urls)

    repetido, _ = carregar()
    assert repetido.qtd_respostas_novas == 0
    assert [f["status"] for f in banco_falso["fechamentos"]] == ["sucesso", "sucesso"]


def test_ipca_vai_em_uma_chamada_por_ano_com_os_meses_publicados(banco_falso):
    carregar()
    periodos = [
        params["parametros"] for (url, _), params in banco_falso["respostas"].items() if "/7060/" in url
    ]
    periodos = [json.loads(texto)["periodo"].split("|") for texto in periodos]
    assert [len(meses) for meses in periodos] == [12] * 6 + [11]
    assert [mes for meses in periodos for mes in meses] == MESES


def test_bcb_usa_o_ano_inteiro_para_a_url_nao_mudar_todo_dia(banco_falso):
    carregar()
    urls = set(url for url, _ in banco_falso["respostas"])
    assert sum("dataFinal=31/12/2026" in url for url in urls) == len(SERIES_BCB)
    carregar(hoje=date(2026, 12, 20))
    assert set(url for url, _ in banco_falso["respostas"]) == urls


def sem_dados(serie, ano):
    trecho = f"bcdata.sgs.{serie}/dados?formato=json&dataInicial=01/01/{ano}"
    return lambda url: (404, SEM_DADOS) if trecho in url else None


def test_dolar_sem_cotacao_em_janeiro_e_aviso(banco_falso):
    carregar(sem_dados("10813", 2027), hoje=date(2027, 1, 1))
    fechamento = banco_falso["fechamentos"][-1]
    assert fechamento["status"] == "sucesso"
    assert "10813 2027 ainda não tem dados" in fechamento["mensagem"]


@pytest.mark.parametrize(
    ("serie", "ano", "hoje"),
    [
        ("10813", 2026, date(2026, 12, 13)),  # fora de janeiro
        ("10813", 2026, date(2027, 1, 2)),  # ano passado
        ("432", 2027, date(2027, 1, 1)),  # a Selic tem valor todo dia, até em feriado
    ],
)
def test_sem_dados_em_qualquer_outro_caso_e_erro(banco_falso, serie, ano, hoje):
    with pytest.raises(ErroIngestao, match=f"{serie} {ano}"):
        carregar(sem_dados(serie, ano), hoje=hoje)
    assert banco_falso["fechamentos"][-1]["status"] == "erro"


def test_falha_em_um_item_nao_para_os_outros_e_o_lote_fecha_como_erro(banco_falso):
    with pytest.raises(ErroIngestao, match=re.escape("9514 2022 N6[N3[35]]")):
        carregar(lambda url: (500, "{}") if "/9514/" in url and "N3[35]" in url else None)
    assert len(banco_falso["respostas"]) == TOTAL_DE_RESPOSTAS - 1
    fechamento = banco_falso["fechamentos"][-1]
    assert (fechamento["status"], fechamento["qtd_respostas_novas"]) == ("erro", 97)
    assert fechamento["qtd_chamadas"] == 98 + len(AGREGADOS) + 2  # as 2 repetições da UF 35


def test_lista_de_periodos_com_erro_nao_para_os_outros_agregados(banco_falso):
    with pytest.raises(ErroIngestao, match="5938 períodos"):
        carregar(lambda url: (500, "{}") if url.endswith("/5938/periodos") else None)
    assert len(banco_falso["respostas"]) == TOTAL_DE_RESPOSTAS - 22


def test_api_fora_do_ar_e_abandonada_mas_a_outra_continua(banco_falso):
    sessao = SessaoFalsa(lambda url: (503, "") if "ibge" in url else None)
    with pytest.raises(ErroIngestao, match="IBGE: o resto"):
        backfill.ingerir_tudo(None, ClienteHttp(sessao), HOJE)
    assert sum("ibge" in url for url in sessao.urls) == 3 * 3
    assert len(banco_falso["respostas"]) == 14


def test_api_que_cai_no_meio_tambem_e_abandonada(banco_falso):
    sessao = SessaoFalsa(lambda url: (503, "") if re.search(r"/6579/periodos/|/5938/|/4714/", url) else None)
    with pytest.raises(ErroIngestao, match="IBGE: o resto"):
        backfill.ingerir_tudo(None, ClienteHttp(sessao), HOJE)
    # 3 anos, cada um com 3 tentativas do lote cheio e 3 UFs de 3 tentativas.
    assert sum("/6579/periodos/" in url for url in sessao.urls) == 3 * (3 + 3 * 3)


def test_erro_do_banco_interrompe_a_carga(monkeypatch):
    def executar_sql(_, sql, params):
        if sql == bronze.INSERIR_RESPOSTA:
            raise RuntimeError("banco fora")
        return []

    monkeypatch.setattr(db, "executar_sql", executar_sql)
    sessao = SessaoFalsa()
    with pytest.raises(RuntimeError):
        backfill.ingerir_tudo(None, ClienteHttp(sessao), HOJE)
    assert len(sessao.urls) == 1


def test_cotacao_nova_gera_so_uma_versao_nova_do_ano_corrente(banco_falso):
    carregar()
    depois = '[{"data":"11/12/2026","valor":"5.74"},{"data":"14/12/2026","valor":"5.75"}]'
    lote, _ = carregar(lambda url: (200, depois) if "10813" in url and "01/01/2026" in url else None)
    assert lote.qtd_respostas_novas == 1


def test_api_instavel_com_ufs_faltando_todo_ano_tambem_e_abandonada(banco_falso):
    """Nunca há 3 UFs seguidas com falha, mas 3 anos seguidos incompletos bastam para desistir."""

    def falha(url):
        uf = re.search(r"N3\[(\d+)", url)
        return (500, "{}") if "N6[all]" in url or (uf and int(uf[1]) % 2 == 0) else None

    with pytest.raises(ErroIngestao, match="IBGE: o resto"):
        carregar(falha)
    assert len({url.split("/")[8] for url, _ in banco_falso["respostas"] if "/6579/" in url}) == 3


def test_log_do_lote_guarda_a_causa_mesmo_com_muitas_falhas(banco_falso):
    def falha(url):
        if "10813/dados?formato=json&dataInicial=01/01/2027" in url:
            return 404, SEM_DADOS
        return (403, "bloqueado") if "/variaveis/" in url else None

    with pytest.raises(ErroIngestao):
        carregar(falha, hoje=date(2027, 1, 1))
    mensagem = banco_falso["fechamentos"][-1]["mensagem"]
    assert "HTTP 403" in mensagem
    assert "7060 2026" in mensagem  # o último que faltou também está na lista
    assert "10813 2027 ainda não tem dados" in mensagem  # o aviso não some quando há erro


# --- pipeline -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("argumentos", "mensagem"),
    [
        (["--modo", "backfill", "--alvo", "oficial"], "--confirmar-oficial"),
        (["--modo", "incremental", "--alvo", "dev"], "T09"),
    ],
)
def test_pipeline_recusa_antes_de_abrir_conexao(monkeypatch, capsys, argumentos, mensagem):
    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", lambda _: pytest.fail("abriu conexão"))
    assert pipeline.main(argumentos) == 1
    assert mensagem in capsys.readouterr().err


def test_falha_na_contagem_nao_esconde_a_carga_incompleta(monkeypatch, capsys):
    def ingerir_tudo(*_):
        raise ErroIngestao("Carga incompleta")

    def contar_respostas(_):
        raise OperationalError("select", {}, Exception("banco fora"))

    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", lambda _: None)
    monkeypatch.setattr(backfill, "ingerir_tudo", ingerir_tudo)
    monkeypatch.setattr(bronze, "contar_respostas", contar_respostas)
    assert pipeline.main(["--modo", "backfill", "--alvo", "dev"]) == 1
    assert "Carga incompleta" in capsys.readouterr().err


def test_pipeline_com_carga_incompleta_mostra_a_contagem_e_devolve_1(monkeypatch, capsys):
    def ingerir_tudo(*_):
        raise ErroServidor("Carga incompleta")

    monkeypatch.setattr(config, "descrever_alvo", lambda alvo: f"ALVO: {alvo}")
    monkeypatch.setattr(db, "criar_engine", lambda _: None)
    monkeypatch.setattr(backfill, "ingerir_tudo", ingerir_tudo)
    monkeypatch.setattr(
        bronze,
        "contar_respostas",
        lambda _: [{"fonte": "BCB", "codigo": "432", "respostas": 7, "pedidos": 7}],
    )
    assert pipeline.main(["--modo", "backfill", "--alvo", "dev"]) == 1
    saida = capsys.readouterr()
    assert "432" in saida.out
    assert "Carga incompleta" in saida.err
