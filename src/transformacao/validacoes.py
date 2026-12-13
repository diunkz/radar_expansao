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


# Municípios que o IBGE publica em todo ano de população e PIB, mesmo sem valor. O 5.571º (Boa Esperança
# do Norte-MT) só tem população a partir de 2025, e não está no PIB nem no Censo.
MINIMO_DE_MUNICIPIOS = 5570
# Nos anos antigos, até 11 municípios que ainda não existiam vêm sem valor (docs/REFERENCIA_APIS.md, nº 7).
MINIMO_COM_VALOR = 5550
# Anos em que o IBGE não publicou a tabela (nº 3). Qualquer outro buraco é falha da carga.
ANOS_NAO_PUBLICADOS = {"populacao_estimada": {2007, 2010, 2022, 2023}, "pib_mil_reais": set()}

SQL_Q1 = """
select
  (select count(*) from silver.dim_municipio) as na_silver,
  (select jsonb_array_length(payload) from bronze.api_respostas
    where fonte = 'IBGE' and parametros->>'recurso' = 'municipios'
    order by ingerido_em desc, id desc limit 1) as na_api
"""

SQL_ANO_MAIS_RECENTE = """
select ano, count(valor) as municipios
from silver.fato_indicador_municipal
where indicador_id = :indicador_id
group by ano
order by ano desc
limit 1
"""

SQL_Q8 = """
select 'fato_indicador_municipal' as tabela, count(*) as repetidas
from (select 1 from silver.fato_indicador_municipal
      group by municipio_id, indicador_id, ano having count(*) > 1) r
union all
select 'fato_indicador_macro', count(*)
from (select 1 from silver.fato_indicador_macro group by data, indicador_id having count(*) > 1) r
"""

# O banco usa UTC: a data de "hoje" é a de São Paulo, igual à regra S8 da carga.
SQL_Q10 = """
select max(data) as ultima,
       count(*) filter (where data > (now() at time zone 'America/Sao_Paulo')::date) as futuras
from silver.fato_indicador_macro
where indicador_id = 'selic_meta'
"""

SQL_Q16 = """
select indicador_id, ano, count(*) as municipios, count(valor) as com_valor
from silver.fato_indicador_municipal
where indicador_id in ('populacao_estimada', 'pib_mil_reais')
group by indicador_id, ano
order by indicador_id, ano
"""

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


def checar_q1(engine: Engine) -> Resultado:
    """A dimensão tem os mesmos municípios da API de localidades."""
    linha = db.executar_sql(engine, SQL_Q1)[0]
    passou = bool(linha["na_api"]) and linha["na_silver"] == linha["na_api"]
    return Resultado(
        "Q1", "Municípios na dimensão", passou, f"silver {linha['na_silver']}, API {linha['na_api']}"
    )


def _checar_ano_mais_recente(
    engine: Engine, codigo: str, nome: str, indicador_id: str, minimo: int
) -> Resultado:
    linhas = db.executar_sql(engine, SQL_ANO_MAIS_RECENTE, {"indicador_id": indicador_id})
    if not linhas:
        return Resultado(codigo, nome, False, "sem dados")
    ano, municipios = linhas[0]["ano"], linhas[0]["municipios"]
    return Resultado(codigo, nome, municipios >= minimo, f"{ano}: {municipios} com valor, mínimo {minimo}")


def checar_q2(engine: Engine) -> Resultado:
    """População completa no ano mais recente."""
    return _checar_ano_mais_recente(engine, "Q2", "População no último ano", "populacao_estimada", 5570)


def checar_q3(engine: Engine) -> Resultado:
    """PIB completo no ano mais recente."""
    return _checar_ano_mais_recente(engine, "Q3", "PIB no último ano", "pib_mil_reais", 5569)


def checar_q8(engine: Engine) -> Resultado:
    """Nenhuma chave repetida nos fatos."""
    linhas = db.executar_sql(engine, SQL_Q8)
    detalhe = "; ".join(f"{x['tabela']}: {x['repetidas']}" for x in linhas)
    return Resultado("Q8", "Chaves repetidas na silver", not any(x["repetidas"] for x in linhas), detalhe)


def checar_q10(engine: Engine) -> Resultado:
    """Selic só até hoje, na data de São Paulo."""
    linha = db.executar_sql(engine, SQL_Q10)[0]
    passou = linha["ultima"] is not None and linha["futuras"] == 0
    return Resultado(
        "Q10", "Selic com data futura", passou, f"{linha['futuras']} futuras, última em {linha['ultima']}"
    )


def checar_q16(engine: Engine) -> Resultado:
    """Nenhum ano faltando nem pela metade: a Q2 e a Q3 só olham o mais recente."""
    nome = "Anos completos de população e PIB"
    linhas = db.executar_sql(engine, SQL_Q16)
    problemas = []
    for indicador_id, anos_sem_dado in ANOS_NAO_PUBLICADOS.items():
        anos = {x["ano"]: x for x in linhas if x["indicador_id"] == indicador_id}
        if not anos:
            return Resultado("Q16", nome, False, "falta população ou PIB")
        for ano in range(min(anos), max(anos) + 1):
            if ano not in anos:
                if ano not in anos_sem_dado:
                    problemas.append(f"{indicador_id}: falta {ano}")
            elif anos[ano]["municipios"] < MINIMO_DE_MUNICIPIOS:
                problemas.append(f"{indicador_id} {ano}: {anos[ano]['municipios']} municípios")
            elif anos[ano]["com_valor"] < MINIMO_COM_VALOR:
                problemas.append(f"{indicador_id} {ano}: {anos[ano]['com_valor']} com valor")
    return Resultado("Q16", nome, not problemas, "; ".join(problemas) or f"{len(linhas)} anos completos")


def checar_q5(engine: Engine) -> Resultado:
    """Pesos somam 1 e há uma penalidade de diluição válida em cada um dos 3 perfis."""
    linhas = db.executar_sql(engine, SQL_Q5)
    passou = len(linhas) == 3 and all(
        linha["soma_pesos"] == 1 and linha["penalidades"] == 1 and 0 < (linha["fator"] or 0) < 0.5
        for linha in linhas
    )
    detalhe = "; ".join(f"{x['perfil']}: soma {x['soma_pesos']}, penalidade {x['fator']}" for x in linhas)
    return Resultado("Q5", "Pesos e penalidade da metodologia", passou, detalhe or "tabela vazia")


CHECAGENS: list[Callable[[Engine], Resultado]] = [
    checar_q1,
    checar_q2,
    checar_q3,
    checar_q5,
    checar_q8,
    checar_q10,
    checar_q16,
]


def validar(engine: Engine) -> int:
    """Roda todas as checagens. Devolve 1 se alguma falhar."""
    print("\nChecagens:")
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

    def rodar() -> int:
        alvo = config.obter_alvo(opcoes.alvo)
        print(config.descrever_alvo(alvo))
        return validar(db.criar_engine(alvo))

    return executar_cli(rodar)


if __name__ == "__main__":
    sys.exit(main())
