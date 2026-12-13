"""Gravação na bronze: a resposta como veio e o registro de cada execução (spec §4.1).

A bronze.api_respostas é append-only. A única atualização é no bronze.log_execucao, para fechar o lote.
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy import Engine

from src.comum import db
from src.comum.config import ocultar_segredos
from src.comum.log import obter_logger
from src.ingestao.requisicao import Resposta

TAMANHO_MAXIMO_MENSAGEM = 1000

INSERIR_RESPOSTA = """
insert into bronze.api_respostas (fonte, endpoint, parametros, url, status_http, payload, lote_id)
values (:fonte, :endpoint, cast(:parametros as jsonb), :url, :status_http, cast(:payload as jsonb),
        cast(:lote_id as uuid))
on conflict (url, payload_hash) do nothing
returning id
"""
ABRIR_LOTE = """
insert into bronze.log_execucao (lote_id, origem) values (cast(:lote_id as uuid), :origem)
"""
FECHAR_LOTE = """
update bronze.log_execucao
set finalizado_em = now(), status = :status, qtd_chamadas = :qtd_chamadas,
    qtd_respostas_novas = :qtd_respostas_novas, mensagem = :mensagem
where lote_id = cast(:lote_id as uuid)
"""


@dataclass
class Lote:
    """Uma execução da ingestão e seus contadores."""

    lote_id: str
    qtd_chamadas: int = 0
    qtd_respostas_novas: int = 0


def salvar_resposta(engine: Engine, resposta: Resposta, lote: Lote) -> bool:
    """Grava a resposta. Devolve False se uma igual (mesma URL e conteúdo) já estava lá."""
    linhas = db.executar_sql(
        engine,
        INSERIR_RESPOSTA,
        {
            "fonte": resposta.fonte,
            "endpoint": resposta.endpoint,
            "parametros": json.dumps(resposta.parametros, ensure_ascii=False),
            "url": resposta.url,
            "status_http": resposta.status_http,
            "payload": resposta.payload,
            "lote_id": lote.lote_id,
        },
    )
    lote.qtd_respostas_novas += len(linhas)
    return bool(linhas)


def abrir_lote(engine: Engine, origem: str) -> Lote:
    lote = Lote(str(uuid4()))
    db.executar_sql(engine, ABRIR_LOTE, {"lote_id": lote.lote_id, "origem": origem})
    return lote


def fechar_lote(engine: Engine, lote: Lote, status: str, mensagem: str | None = None) -> None:
    db.executar_sql(
        engine,
        FECHAR_LOTE,
        {
            "lote_id": lote.lote_id,
            "status": status,
            "qtd_chamadas": lote.qtd_chamadas,
            "qtd_respostas_novas": lote.qtd_respostas_novas,
            "mensagem": mensagem and ocultar_segredos(mensagem)[:TAMANHO_MAXIMO_MENSAGEM],
        },
    )


@contextmanager
def execucao(engine: Engine, origem: str) -> Iterator[Lote]:
    """Abre o lote e garante o fechamento: 'sucesso' no fim, ou 'erro' com a mensagem."""
    lote = abrir_lote(engine, origem)
    try:
        yield lote
    except BaseException as erro:  # inclui Ctrl+C: o lote não pode ficar 'rodando' para sempre
        try:
            fechar_lote(engine, lote, "erro", f"{type(erro).__name__}: {erro}")
        except Exception as falha:  # o erro que interessa é o original
            obter_logger(__name__).error(
                "O lote %s ficou 'rodando' no log: %s", lote.lote_id, ocultar_segredos(str(falha))
            )
        raise
    fechar_lote(engine, lote, "sucesso")
