"""Roda as transformações dentro do banco. Por enquanto, a silver; a gold entra na T07.

    python -m src.transformacao.executar [--alvo dev|oficial] [--confirmar-oficial]

A regra de negócio fica na função SQL (spec D-01): o n8n chama a mesma função.
"""

import argparse
import sys
from typing import Any

from sqlalchemy import Engine

from src.comum import config, db
from src.comum.cli import executar_cli

CARREGAR_SILVER = "select * from silver.fn_carregar_silver()"


def mostrar(titulo: str, linhas: list[dict[str, Any]]) -> None:
    print(f"\n{titulo}")
    print(f"  {'etapa':<27}{'inseridas':>10}{'atualizadas':>13}{'rejeitadas':>12}")
    for x in linhas:
        print(
            f"  {x['etapa']:<27}{x['linhas_inseridas']:>10}{x['linhas_atualizadas']:>13}{x['rejeitados']:>12}"
        )


def carregar_silver(engine: Engine) -> list[dict[str, Any]]:
    """Leva a bronze para a silver. Devolve, por etapa, as linhas inseridas, atualizadas e rejeitadas."""
    linhas = db.executar_sql(engine, CARREGAR_SILVER)
    mostrar("Silver:", linhas)
    return linhas


def rodar(opcoes: argparse.Namespace) -> None:
    alvo = config.obter_alvo(opcoes.alvo)
    print(config.descrever_alvo(alvo))
    db.exigir_confirmacao(alvo, opcoes.confirmar_oficial)
    carregar_silver(db.criar_engine(alvo))


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Carrega a silver a partir da bronze.")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    leitor.add_argument("--confirmar-oficial", action="store_true", help="obrigatório para gravar no oficial")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: rodar(opcoes))


if __name__ == "__main__":
    sys.exit(main())
