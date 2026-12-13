"""Confere se o alvo responde. Só lê: python -m src.comum.testar_conexao [--alvo dev|oficial]"""

import argparse
import sys

from src.comum import config, db
from src.comum.cli import executar_cli


def testar(alvo_cli: str | None) -> None:
    alvo = config.obter_alvo(alvo_cli)
    print(config.descrever_alvo(alvo))
    linhas = db.executar_sql(db.criar_engine(alvo), "select version() as versao")
    print(f"Conexão ok: {linhas[0]['versao']}")


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Testa a conexão com o banco do alvo escolhido.")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: testar(opcoes.alvo))


if __name__ == "__main__":
    sys.exit(main())
