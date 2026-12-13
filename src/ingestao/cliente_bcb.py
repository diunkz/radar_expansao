"""Cliente das séries do Banco Central, o SGS (spec §3.2). Devolve a resposta como veio."""

import os
from datetime import date

from src.ingestao.requisicao import (
    ClienteHttp,
    ErroIngestao,
    ErroSemDados,
    Resposta,
    exigir_lista_com_dados,
)

BASE_PADRAO = "https://api.bcb.gov.br"
FORMATO_DATA = "%d/%m/%Y"
SEM_DADOS_NA_JANELA = "Value(s) not found"


class ClienteBcb:
    def __init__(self, http: ClienteHttp | None = None):
        self.http = http or ClienteHttp()
        self.base = (os.getenv("BCB_BASE_URL") or BASE_PADRAO).rstrip("/")

    def buscar_serie(self, codigo: str, data_inicial: date, data_final: date) -> Resposta:
        """Busca uma série entre duas datas. O BCB recusa pedido sem datas ou com mais de 10 anos."""
        if data_inicial > data_final:
            raise ErroIngestao(f"Datas invertidas na série {codigo}: {data_inicial} a {data_final}.")
        endpoint = f"/dados/serie/bcdata.sgs.{codigo}/dados"
        datas = {
            "dataInicial": data_inicial.strftime(FORMATO_DATA),
            "dataFinal": data_final.strftime(FORMATO_DATA),
        }
        consulta = "&".join(f"{nome}={valor}" for nome, valor in {"formato": "json", **datas}.items())
        url = f"{self.base}{endpoint}?{consulta}"
        try:
            status, payload = self.http.obter(url)
        except ErroIngestao as erro:
            # Série que não existe também dá 404, mas com outro texto: essa continua sendo erro.
            if SEM_DADOS_NA_JANELA in str(erro):
                raise ErroSemDados(f"O BCB não tem dados nesta janela: {url}") from erro
            raise
        exigir_lista_com_dados(url, payload)
        return Resposta("BCB", endpoint, {"serie": codigo, **datas}, url, status, payload)
