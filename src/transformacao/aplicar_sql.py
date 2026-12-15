"""Aplica um arquivo .sql ou uma consulta no banco definido em DATABASE_URL."""

import argparse
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ARQUIVO_ENV = Path(__file__).resolve().parents[2] / ".env"


def ler_argumentos():
    parser = argparse.ArgumentParser(description=__doc__)
    origem = parser.add_mutually_exclusive_group(required=True)
    origem.add_argument("arquivo", nargs="?", type=Path, help="arquivo .sql a executar")
    origem.add_argument("--query", help="consulta a executar, com o resultado impresso")
    return parser.parse_args()


def executar(url, sql, mostrar_resultado):
    """Roda tudo em uma transação: qualquer erro desfaz o conjunto."""
    with psycopg.connect(url, connect_timeout=15, sslmode="require") as conexao:
        cursor = conexao.execute(sql)
        while mostrar_resultado:
            imprimir(cursor)
            if not cursor.nextset():
                break


def imprimir(cursor):
    if cursor.description is None:
        print(cursor.statusmessage)
        return
    print(" | ".join(coluna.name for coluna in cursor.description))
    for linha in cursor:
        print(" | ".join("NULL" if valor is None else str(valor) for valor in linha))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    argumentos = ler_argumentos()

    load_dotenv(ARQUIVO_ENV, encoding="utf-8")
    url = os.getenv("DATABASE_URL")
    if not url:
        sys.exit("Erro: DATABASE_URL não definida. Preencha o .env.")

    try:
        sql = argumentos.query or argumentos.arquivo.read_text(encoding="utf-8")
        executar(url, sql, mostrar_resultado=bool(argumentos.query))
    except (OSError, psycopg.Error) as erro:
        mensagem = str(erro).replace(url, "***")
        sys.exit(f"Erro ({type(erro).__name__}): {mensagem}")

    if argumentos.arquivo:
        print(f"Aplicado: {argumentos.arquivo}")


if __name__ == "__main__":
    main()
