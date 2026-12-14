"""Roda as transformações dentro do banco: silver, checagens, gold, checagens e o resumo do resultado.

    python -m src.transformacao.executar [--alvo dev|oficial] [--confirmar-oficial]

A regra de negócio fica nas funções SQL (spec D-01): o n8n chama as mesmas funções.
"""

import argparse
import sys
from typing import Any

from sqlalchemy import Engine

from src.comum import config, db
from src.comum.cli import executar_cli
from src.transformacao import validacoes

CARREGAR_SILVER = "select * from silver.fn_carregar_silver()"
CARREGAR_GOLD = "select * from gold.fn_carregar_gold()"

TOP_10 = """
select posicao_nacional, municipio_nome || '-' || uf_sigla as cidade, round(nota_base, 1) as nota_base,
       case when alerta_diluicao then 'sim'
            when alerta_diluicao is null then 'sem dado' else '' end as alerta,
       case when pib_atipico then 'PIB atípico'
            when pib_atipico is null then 'PIB sem dado' else '' end as aviso,
       nota_final, posicao_sem_penalidade, posicao_pesos_iguais
from gold.ranking_expansao
where posicao_nacional <= 10
order by posicao_nacional
"""

# Quem está acima da última recomendada e ficou de fora tem, na lista, uma cidade da mesma região.
RECOMENDADAS = """
select posicao_recomendada, posicao_nacional, municipio_nome || '-' || uf_sigla as cidade, nota_final,
       regiao_imediata_nome,
       (select round(valor_max) from gold.metodologia_ranking
         where perfil = 'proximidade' and item_id = 'recomendacao_por_regiao') as por_regiao
from gold.ranking_expansao
where posicao_recomendada is not null
   or posicao_nacional < (select max(posicao_nacional) from gold.ranking_expansao
                           where posicao_recomendada is not null)
order by posicao_nacional
"""

# Robustez: quantas do Top 10 continuam nele com a outra regra (prd.md §5.5, estável com 7 ou mais).
ESTABILIDADE = """
select count(*) filter (where posicao_pesos_iguais <= 10)   as com_pesos_iguais,
       count(*) filter (where posicao_sem_penalidade <= 10) as sem_penalidade
from gold.ranking_expansao
where posicao_nacional <= 10
"""
SAIRAM_PELA_PENALIDADE = """
select municipio_nome || '-' || uf_sigla as cidade, posicao_sem_penalidade, posicao_nacional
from gold.ranking_expansao
where posicao_sem_penalidade <= 10 and posicao_nacional > 10
order by posicao_sem_penalidade
"""
MOMENTO = """
select data_referencia, sinal_juros, sinal_inflacao, sinal_cambio, sinal_margem, pontuacao, leitura_geral,
       leitura_mes_anterior, lojas_recomendadas_agora, texto_explicativo
from gold.momento_expansao
"""
MINIMO_ESTAVEL = 7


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


def carregar_gold(engine: Engine) -> None:
    """Recarrega a gold a partir da silver."""
    print("\nGold:")
    for x in db.executar_sql(engine, CARREGAR_GOLD):
        print(f"  {x['etapa']:<27}{x['linhas']:>10}")


def mostrar_resultado(engine: Engine) -> None:
    """Top 10, estabilidade do ranking, efeito da penalidade e semáforo, para conferir no terminal."""
    print("\nTop 10 (perfil proximidade):")
    print(
        f"  {'':>3} {'cidade':<28}{'base':>6}{'alerta':>10}{'final':>7}"
        f"{'sem desconto':>14}{'pesos iguais':>14}"
    )
    for x in db.executar_sql(engine, TOP_10):
        print(
            f"  {x['posicao_nacional']:>2}º {x['cidade']:<28}{x['nota_base']:>6}{x['alerta']:>10}"
            f"{x['nota_final']:>7}{x['posicao_sem_penalidade']:>13}º{x['posicao_pesos_iguais']:>13}º"
            f"  {x['aviso']}"
        )
    recomendadas = db.executar_sql(engine, RECOMENDADAS)
    print(f"\nRecomendação (no máximo {recomendadas[0]['por_regiao']} por região imediata):")
    for x in recomendadas:
        lugar = f"{x['posicao_recomendada']}ª loja" if x["posicao_recomendada"] else "pulada"
        print(
            f"  {lugar:<8} {x['cidade']:<28}{x['nota_final']:>6}  {x['posicao_nacional']}º no ranking, "
            f"região de {x['regiao_imediata_nome']}"
        )
    estabilidade = db.executar_sql(engine, ESTABILIDADE)[0]
    iguais = estabilidade["com_pesos_iguais"]
    print(
        f"Com pesos iguais, {iguais} das 10 continuam no Top 10: "
        f"{'estável' if iguais >= MINIMO_ESTAVEL else 'sensível aos pesos'}."
    )
    print(f"Sem a penalidade, {estabilidade['sem_penalidade']} das 10 continuam no Top 10.")
    sairam = [
        f"{x['cidade']} ({x['posicao_sem_penalidade']}º para {x['posicao_nacional']}º)"
        for x in db.executar_sql(engine, SAIRAM_PELA_PENALIDADE)
    ]
    print(f"Saíram do Top 10 pela penalidade: {', '.join(sairam) or 'nenhuma'}.")
    for x in db.executar_sql(engine, MOMENTO):
        print(
            f"\nSemáforo de {x['data_referencia']:%m/%Y}: {x['leitura_geral']} ({x['pontuacao']:+d}). "
            f"Juros {x['sinal_juros']}, inflação {x['sinal_inflacao']}, câmbio {x['sinal_cambio']}, "
            f"margem {x['sinal_margem']}. "
            f"Mês anterior: {x['leitura_mes_anterior'] or 'sem dado'}. "
            f"Total de lojas do plano: {x['lojas_recomendadas_agora']}."
            f"\n  {x['texto_explicativo']}"
        )


def transformar(engine: Engine) -> int:
    """Da bronze até a gold. Devolve 1 se uma checagem falhar; com a silver ruim, a gold fica como estava."""
    carregar_silver(engine)
    if validacoes.validar(engine, validacoes.ANTES_DA_GOLD):
        print("A gold não foi recarregada: corrija a falha acima e rode de novo.", file=sys.stderr)
        return 1
    carregar_gold(engine)
    if validacoes.validar(engine, validacoes.DEPOIS_DA_GOLD):
        print("A gold já foi trocada e está com problema: corrija e rode de novo.", file=sys.stderr)
        return 1
    mostrar_resultado(engine)
    return 0


def rodar(opcoes: argparse.Namespace) -> int:
    alvo = config.obter_alvo(opcoes.alvo)
    print(config.descrever_alvo(alvo))
    db.exigir_confirmacao(alvo, opcoes.confirmar_oficial)
    return transformar(db.criar_engine(alvo))


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Carrega a silver e a gold a partir da bronze.")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    leitor.add_argument("--confirmar-oficial", action="store_true", help="obrigatório para gravar no oficial")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: rodar(opcoes))


if __name__ == "__main__":
    sys.exit(main())
