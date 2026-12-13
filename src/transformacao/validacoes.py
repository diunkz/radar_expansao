"""Checagens de qualidade (spec §10). Só lê: python -m src.transformacao.validacoes [--alvo dev|oficial]

Cada checagem entra aqui junto com a tarefa que cria o dado que ela confere.
"""

import argparse
import sys
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import Engine

from src.comum import config, db
from src.comum.cli import executar_cli


@dataclass(frozen=True)
class Resultado:
    codigo: str
    nome: str
    passou: bool
    detalhe: str


SQL_Q5 = """
select
  perfil,
  sum(peso) filter (where item_tipo = 'criterio')           as soma_pesos,
  count(*)  filter (where item_id = 'penalidade_diluicao')  as penalidades,
  max(fator) filter (where item_id = 'penalidade_diluicao') as fator
from gold.metodologia_ranking
group by perfil
order by perfil
"""


def checar_q5(engine: Engine) -> Resultado:
    """Pesos somam 1 e há uma penalidade de diluição válida em cada um dos 3 perfis."""
    linhas = db.executar_sql(engine, SQL_Q5)
    passou = len(linhas) == 3 and all(
        linha["soma_pesos"] == 1 and linha["penalidades"] == 1 and 0 < (linha["fator"] or 0) < 0.5
        for linha in linhas
    )
    detalhe = "; ".join(f"{x['perfil']}: soma {x['soma_pesos']}, penalidade {x['fator']}" for x in linhas)
    return Resultado("Q5", "Pesos e penalidade da metodologia", passou, detalhe or "tabela vazia")


CHECAGENS: list[Callable[[Engine], Resultado]] = [checar_q5]


def validar(alvo_cli: str | None) -> int:
    alvo = config.obter_alvo(alvo_cli)
    print(config.descrever_alvo(alvo))
    engine = db.criar_engine(alvo)
    resultados = [checar(engine) for checar in CHECAGENS]
    for r in resultados:
        print(f"  {'ok   ' if r.passou else 'FALHA'} {r.codigo:<4} {r.nome} ({r.detalhe})")
    falhas = sum(not r.passou for r in resultados)
    print(f"Checagens: {len(resultados)}, falhas: {falhas}.")
    return 1 if falhas else 0


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Roda as checagens de qualidade no alvo escolhido.")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: validar(opcoes.alvo))


if __name__ == "__main__":
    sys.exit(main())
