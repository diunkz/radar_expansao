"""Roda o pipeline do Radar num comando. Ingestão, silver e checagens; a gold entra na T07.

    python -m src.pipeline --modo backfill [--alvo dev|oficial] [--confirmar-oficial]

Reexecutar não duplica: a resposta igual à que já está na bronze é ignorada.
Carga incompleta para antes da silver.
"""

import argparse
import sys
from contextlib import suppress
from datetime import date

from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.comum import config, db
from src.comum.cli import executar_cli
from src.ingestao import backfill, bronze
from src.ingestao.requisicao import ClienteHttp, ErroIngestao
from src.transformacao import executar, validacoes


def mostrar_contagem(engine: Engine) -> None:
    print("\nBronze, por fonte e código:")
    print(f"  {'fonte':<6}{'código':<13}{'respostas':>10}{'pedidos':>9}")
    for linha in bronze.contar_respostas(engine):
        print(f"  {linha['fonte']:<6}{linha['codigo']:<13}{linha['respostas']:>10}{linha['pedidos']:>9}")


def rodar(opcoes: argparse.Namespace) -> int:
    alvo = config.obter_alvo(opcoes.alvo)
    print(config.descrever_alvo(alvo))
    db.exigir_confirmacao(alvo, opcoes.confirmar_oficial)
    if opcoes.modo == "incremental":
        raise config.ErroRadar("O modo incremental ainda não existe: entra na T09. Use --modo backfill.")

    engine = db.criar_engine(alvo)
    try:
        lote = backfill.ingerir_tudo(engine, ClienteHttp(), date.today())
    except ErroIngestao:  # carga incompleta: o pipeline para aqui, antes da silver
        with suppress(SQLAlchemyError):  # o erro que interessa é o da carga
            mostrar_contagem(engine)
        raise
    mostrar_contagem(engine)
    print(f"\nChamadas: {lote.qtd_chamadas}. Linhas novas na bronze: {lote.qtd_respostas_novas}.")
    executar.carregar_silver(engine)
    return validacoes.validar(engine)


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Roda o pipeline do Radar de Expansão.")
    leitor.add_argument("--modo", required=True, choices=("backfill", "incremental"))
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    leitor.add_argument("--confirmar-oficial", action="store_true", help="obrigatório para gravar no oficial")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: rodar(opcoes))


if __name__ == "__main__":
    sys.exit(main())
