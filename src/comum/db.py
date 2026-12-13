"""Acesso ao PostgreSQL do Supabase. Todo SQL com valores usa parâmetros (:nome), nunca f-string."""

from typing import Any

import pandas as pd
from sqlalchemy import Engine, create_engine, text

from src.comum.config import ErroConfiguracao, url_banco

TIMEOUT_CONEXAO_SEGUNDOS = 15


def criar_engine(alvo: str) -> Engine:
    """Cria a conexão com o alvo. `hide_parameters` mantém os valores fora das mensagens de erro."""
    return create_engine(
        url_banco(alvo),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": TIMEOUT_CONEXAO_SEGUNDOS},
    )


def executar_sql(engine: Engine, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Executa um comando numa transação (erro desfaz tudo) e devolve as linhas, se houver."""
    with engine.begin() as conexao:
        resultado = conexao.execute(text(sql), params or {})
        return [dict(linha) for linha in resultado.mappings()] if resultado.returns_rows else []


def ler_df(engine: Engine, sql: str, params: dict[str, Any] | None = None) -> pd.DataFrame:
    """Lê uma consulta como DataFrame."""
    with engine.connect() as conexao:
        return pd.read_sql(text(sql), conexao, params=params or {})


def exigir_confirmacao(alvo: str, confirmado: bool) -> None:
    """Trava de escrita: no oficial, só com --confirmar-oficial (agents.md §4)."""
    if alvo == "oficial" and not confirmado:
        raise ErroConfiguracao(
            "Este comando escreve no banco oficial. Se é isso mesmo, repita com --confirmar-oficial."
        )
