"""Cliente das APIs do IBGE: localidades v1 e agregados v3 (spec §3.1 e §3.3).

Devolve as respostas como vieram; quem grava é o bronze.py e quem transforma é a silver.
"""

import os
import re
from collections.abc import Iterator

from src.comum.log import obter_logger
from src.ingestao.catalogo import UFS
from src.ingestao.requisicao import (
    ClienteHttp,
    ErroIngestao,
    ErroServidor,
    ErroTemporario,
    Resposta,
    exigir_lista_com_dados,
    ler_json,
)

BASE_PADRAO = "https://servicodados.ibge.gov.br"
TODOS_OS_MUNICIPIOS = "N6[all]"
PERIODO_UNICO = re.compile(r"\d{4}")
PERIODOS = re.compile(r"\d{4}(\d{2})?(\|\d{4}(\d{2})?)*")
LIMITE_UFS_SEGUIDAS_COM_FALHA = 3


class ClienteIbge:
    def __init__(self, http: ClienteHttp | None = None):
        self.http = http or ClienteHttp()
        self.base = (os.getenv("IBGE_BASE_URL") or BASE_PADRAO).rstrip("/")
        self.log = obter_logger(__name__)

    def _buscar(self, endpoint: str, consulta: dict[str, str], parametros: dict[str, str]) -> Resposta:
        # A URL gravada é a forma legível, sem %5B nem %7C: ela faz parte da chave da bronze e o
        # n8n grava igual. Quem codifica para a rede é o requests.
        url = f"{self.base}{endpoint}"
        if consulta:
            url += "?" + "&".join(f"{nome}={valor}" for nome, valor in consulta.items())
        status, payload = self.http.obter(url)
        exigir_lista_com_dados(url, payload)
        return Resposta("IBGE", endpoint, parametros, url, status, payload)

    def buscar_localidades(self, recurso: str) -> Resposta:
        """Baixa um recurso de LOCALIDADES. Municípios vêm no modo nivelado: ver pegadinha nº 1."""
        consulta = {"view": "nivelado"} if recurso == "municipios" else {}
        return self._buscar(f"/api/v1/localidades/{recurso}", consulta, {"recurso": recurso, **consulta})

    def buscar_periodos(self, agregado: str) -> list[str]:
        """Lista os períodos publicados, em ordem. É consulta de controle: não vai para a bronze."""
        resposta = self._buscar(f"/api/v3/agregados/{agregado}/periodos", {}, {})
        return sorted(str(periodo["id"]) for periodo in ler_json(resposta.payload))

    def buscar_agregado(
        self,
        agregado: str,
        periodo: str,
        variaveis: str,
        localidades: str = TODOS_OS_MUNICIPIOS,
        classificacao: str | None = None,
    ) -> Iterator[Resposta]:
        """Busca um período. Devolve 1 resposta ou, se o lote cheio falhar, 1 por UF (spec §3.3)."""
        formato = PERIODO_UNICO if localidades == TODOS_OS_MUNICIPIOS else PERIODOS
        if not formato.fullmatch(periodo):
            raise ErroIngestao(
                f"Período inválido: {periodo!r}. Com todos os municípios, use um ano por vez (2026); "
                "nos outros casos, anos ou meses separados por | (202610|202611). 'all' não é aceito."
            )
        try:
            yield self._buscar_lote(agregado, periodo, variaveis, localidades, classificacao)
            return
        except ErroServidor as erro:
            if localidades != TODOS_OS_MUNICIPIOS:
                raise
            self.log.warning("%s Passo a buscar por UF.", erro)

        falhas: list[str] = []
        seguidas = 0
        for uf in UFS:
            try:
                yield self._buscar_lote(agregado, periodo, variaveis, f"N6[N3[{uf}]]", classificacao)
                seguidas = 0
            except ErroTemporario as erro:
                self.log.error("UF %s: %s", uf, erro)
                falhas.append(str(uf))
                seguidas += 1
                if seguidas == LIMITE_UFS_SEGUIDAS_COM_FALHA:
                    raise ErroTemporario(
                        f"Agregado {agregado}, período {periodo}: {seguidas} UFs seguidas falharam "
                        f"(parei na {uf}). A API parece fora do ar; rode de novo mais tarde."
                    ) from erro
        if falhas:
            raise ErroTemporario(
                f"Agregado {agregado}, período {periodo}: faltaram as UFs {', '.join(falhas)}. "
                "O que chegou está salvo; rode de novo para completar."
            )

    def _buscar_lote(
        self, agregado: str, periodo: str, variaveis: str, localidades: str, classificacao: str | None
    ) -> Resposta:
        consulta = {"localidades": localidades}
        if classificacao:
            consulta["classificacao"] = classificacao
        return self._buscar(
            f"/api/v3/agregados/{agregado}/periodos/{periodo}/variaveis/{variaveis}",
            consulta,
            {"agregado": agregado, "variavel": variaveis, "periodo": periodo, **consulta},
        )
