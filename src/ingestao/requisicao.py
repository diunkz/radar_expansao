"""Chamada HTTP única da ingestão: tempo limite, novas tentativas, pausa e erro classificado.

Só devolve resposta HTTP 200 com JSON válido, no texto exato que a API mandou.
"""

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any

import requests
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential
from urllib3.exceptions import ReadTimeoutError

from src.comum.config import ErroRadar, carregar_env
from src.comum.log import obter_logger

TENTATIVAS = 3  # com esperas de 2 s e 4 s entre elas
TIMEOUT_PADRAO_SEGUNDOS = 60
PAUSA_PADRAO_SEGUNDOS = 0.5
USER_AGENT_PADRAO = "radar-expansao/1.0 (projeto academico)"


class ErroIngestao(ErroRadar):
    """A API recusou o pedido ou respondeu algo que não serve. Repetir não adianta."""


class ErroSemDados(ErroIngestao):
    """O pedido está certo, mas a API ainda não tem dados para ele."""


class ErroTemporario(ErroIngestao):
    """Falha que pode passar: rede, excesso de chamadas ou resposta cortada. Vale repetir."""


class ErroServidor(ErroTemporario):
    """HTTP 5xx ou tempo esgotado. No IBGE, é também o sinal de pedido grande demais (spec §3.3)."""


@dataclass(frozen=True)
class Resposta:
    """O que vai para a bronze.api_respostas."""

    fonte: str
    endpoint: str
    parametros: dict[str, str]
    url: str
    status_http: int
    payload: str = field(repr=False)  # texto do JSON, sem transformação


class ClienteHttp:
    """Faz as chamadas de uma execução e conta quantas foram, incluindo as repetidas."""

    def __init__(self, sessao: requests.Session | None = None):
        carregar_env()
        self.sessao = sessao or requests.Session()
        self.sessao.headers["User-Agent"] = os.getenv("USER_AGENT") or USER_AGENT_PADRAO
        self.timeout = float(os.getenv("TIMEOUT_SEGUNDOS") or TIMEOUT_PADRAO_SEGUNDOS)
        self.pausa = float(os.getenv("PAUSA_ENTRE_CHAMADAS") or PAUSA_PADRAO_SEGUNDOS)
        self.qtd_chamadas = 0
        self.log = obter_logger(__name__)

    def obter(self, url: str) -> tuple[int, str]:
        """Devolve (status, texto do JSON). Repete só o que pode passar sozinho."""
        for tentativa in Retrying(
            stop=stop_after_attempt(TENTATIVAS),
            wait=wait_exponential(multiplier=2, max=8),
            retry=retry_if_exception_type(ErroTemporario),
            sleep=time.sleep,
            before_sleep=lambda estado: self.log.warning("%s Vou repetir.", estado.outcome.exception()),
            reraise=True,
        ):
            with tentativa:
                return self._chamar(url)
        raise AssertionError("inalcançável: reraise=True devolve o último erro")

    def _chamar(self, url: str) -> tuple[int, str]:
        if self.qtd_chamadas:
            time.sleep(self.pausa)
        self.qtd_chamadas += 1
        try:
            resposta = self.sessao.get(url, timeout=self.timeout)
        except requests.exceptions.ReadTimeout as erro:
            raise ErroServidor(f"Sem resposta em {self.timeout:.0f} s: {url}") from erro
        except requests.exceptions.RequestException as erro:
            # O requests avisa como ConnectionError quando o tempo esgota no meio da resposta.
            if erro.args and isinstance(erro.args[0], ReadTimeoutError):
                raise ErroServidor(f"A resposta parou no meio: {url}") from erro
            raise ErroTemporario(f"Falha de rede ({type(erro).__name__}): {url}") from erro

        status = resposta.status_code
        if status >= 500:
            raise ErroServidor(f"HTTP {status}: {url}")
        if status == 429:
            raise ErroTemporario(f"HTTP 429 (chamadas demais): {url}")
        if status != 200:
            raise ErroIngestao(f"HTTP {status}: {url} | {_ler_texto(resposta.content)[:200]}")
        try:
            texto = resposta.content.decode("utf-8")
            json.loads(texto)
        except ValueError as erro:
            raise ErroTemporario(f"A resposta não é um JSON válido: {url}") from erro
        return status, texto


def _ler_texto(conteudo: bytes) -> str:
    """Texto de uma mensagem de erro. O BCB diz que manda UTF-8, mas os erros vêm em Latin-1."""
    try:
        return conteudo.decode("utf-8")
    except UnicodeDecodeError:
        return conteudo.decode("latin-1")


def exigir_lista_com_dados(url: str, payload: str) -> None:
    """Recusa HTTP 200 sem dados. Um objeto de erro na bronze travaria a silver e não sairia mais."""
    conteudo = json.loads(payload)
    if not isinstance(conteudo, list) or not conteudo:
        raise ErroIngestao(f"A API não tem dados para este pedido: {url} | {payload[:200]}")


def ler_json(texto: str) -> Any:
    """Para consultas de controle (ex.: períodos). O que vai para a bronze segue como texto."""
    return json.loads(texto)
