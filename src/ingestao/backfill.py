"""Carga de um agregado do IBGE na bronze. A carga completa (IBGE + BCB) entra na T05.

    python -m src.ingestao.backfill --agregado 6579 --periodo 2026 [--alvo dev|oficial] [--confirmar-oficial]

Reexecutar não duplica: a resposta igual à que já está na bronze é ignorada.
"""

import argparse
import sys

from sqlalchemy import Engine

from src.comum import config, db
from src.comum.cli import executar_cli
from src.ingestao import bronze
from src.ingestao.catalogo import AGREGADOS
from src.ingestao.cliente_ibge import ClienteIbge


def ingerir_agregado(engine: Engine, cliente: ClienteIbge, codigo: str, periodo: str) -> bronze.Lote:
    """Busca um período do agregado e grava cada resposta assim que chega."""
    item = AGREGADOS[codigo]
    chamadas_antes = cliente.http.qtd_chamadas
    with bronze.execucao(engine, "manual") as lote:
        try:
            for localidades in item.localidades:
                for resposta in cliente.buscar_agregado(
                    item.codigo, periodo, item.variaveis, localidades, item.classificacao
                ):
                    nova = bronze.salvar_resposta(engine, resposta, lote)
                    print(f"  {'nova   ' if nova else 'já tinha'} {resposta.url}")
        finally:
            lote.qtd_chamadas = cliente.http.qtd_chamadas - chamadas_antes
    return lote


def ingerir(opcoes: argparse.Namespace) -> None:
    alvo = config.obter_alvo(opcoes.alvo)
    print(config.descrever_alvo(alvo))
    db.exigir_confirmacao(alvo, opcoes.confirmar_oficial)
    lote = ingerir_agregado(db.criar_engine(alvo), ClienteIbge(), opcoes.agregado, opcoes.periodo)
    print(f"Chamadas: {lote.qtd_chamadas}. Linhas novas na bronze: {lote.qtd_respostas_novas}.")


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Grava na bronze um período de um agregado do IBGE.")
    leitor.add_argument("--agregado", required=True, choices=sorted(AGREGADOS))
    leitor.add_argument("--periodo", required=True, help="ano (2026) ou mês (202611), conforme a tabela")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    leitor.add_argument("--confirmar-oficial", action="store_true", help="obrigatório para gravar no oficial")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: ingerir(opcoes))


if __name__ == "__main__":
    sys.exit(main())
