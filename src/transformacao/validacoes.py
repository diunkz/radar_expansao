"""Checagens de qualidade (spec §10). Só lê: python -m src.transformacao.validacoes [--alvo dev|oficial]

Cada checagem entra aqui junto com a tarefa que cria o dado que ela confere.
"""

import argparse
import sys
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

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
# Só têm um ano. Sem eles, a cidade fica sem crescimento, idosos, renda ou densidade e sai do ranking.
INDICADORES_DO_CENSO = (
    "populacao_censo",
    "populacao_60_mais_censo",
    "area_km2",
    "renda_mensal_por_pessoa_censo",
)

SQL_Q1 = """
with api as (
  select x
  from jsonb_array_elements((select payload from bronze.api_respostas
                              where fonte = 'IBGE' and parametros->>'recurso' = 'municipios'
                                and parametros->>'view' = 'nivelado'
                              order by ingerido_em desc, id desc limit 1)) x
)
select
  (select count(*) from silver.dim_municipio) as na_silver,
  (select count(*) from api) as na_api,
  (select count(*) from api
   left join silver.dim_municipio m on m.municipio_id = (api.x->>'municipio-id')::int
   where m.regiao_imediata_id is null
      or m.regiao_imediata_id <> (api.x->>'regiao-imediata-id')::int) as regioes_erradas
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
where indicador_id in ('populacao_estimada', 'pib_mil_reais',
                       'populacao_censo', 'populacao_60_mais_censo', 'area_km2',
                       'renda_mensal_por_pessoa_censo')
group by indicador_id, ano
order by indicador_id, ano
"""

SQL_Q5 = """
select
  perfil,
  sum(peso) filter (where item_tipo = 'criterio')           as soma_pesos,
  count(*)  filter (where item_id = 'penalidade_diluicao')  as penalidades,
  max(fator) filter (where item_id = 'penalidade_diluicao') as fator,
  count(peso) filter (where item_id in ('crescimento', 'envelhecimento', 'renda', 'densidade', 'escala'))
    as criterios,
  count(*) filter (where item_id = 'filtro_populacao' and valor_min < valor_max) as faixas,
  count(*) filter (where item_id = 'aviso_pib_atipico' and valor_max > 0) as avisos,
  count(*) filter (where item_tipo = 'recomendacao' and valor_max >= 1) as recomendacoes,
  (select count(*) from silver.dim_municipio m
    where max(t.valor_texto) filter (where t.item_id = 'filtro_regiao_cliente')
          = any (m.regioes_metropolitanas)) as na_regiao
from gold.metodologia_ranking t
group by perfil
order by perfil
"""
# A Região Metropolitana de São Paulo tem 39 municípios. Com a lista do IBGE pela metade, uma cidade onde o
# cliente já atua entraria no ranking. Mudou a região do cliente (PRD §5.1)? Mude aqui também.
MINIMO_NA_REGIAO_DO_CLIENTE = 39


def checar_q1(engine: Engine) -> Resultado:
    """A dimensão tem os mesmos municípios da API de localidades, cada um na região imediata certa."""
    linha = db.executar_sql(engine, SQL_Q1)[0]
    passou = bool(linha["na_api"]) and linha["na_silver"] == linha["na_api"] and linha["regioes_erradas"] == 0
    detalhe = (
        f"silver {linha['na_silver']}, API {linha['na_api']}, {linha['regioes_erradas']} com região errada"
    )
    return Resultado("Q1", "Municípios na dimensão", passou, detalhe)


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
    nome = "Anos completos de população, PIB e Censo"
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
    for indicador_id in INDICADORES_DO_CENSO:
        com_valor = max((x["com_valor"] for x in linhas if x["indicador_id"] == indicador_id), default=0)
        if com_valor < MINIMO_DE_MUNICIPIOS:
            problemas.append(f"{indicador_id}: {com_valor} com valor")
    return Resultado("Q16", nome, not problemas, "; ".join(problemas) or f"{len(linhas)} anos conferidos")


def checar_q5(engine: Engine) -> Resultado:
    """Cada um dos 3 perfis tem os 5 pesos somando 1, os filtros, a penalidade, o aviso e a recomendação."""
    linhas = db.executar_sql(engine, SQL_Q5)
    passou = len(linhas) == 3 and all(
        linha["soma_pesos"] == 1
        and linha["criterios"] == 5
        and linha["faixas"] == 1
        and linha["penalidades"] == 1
        and linha["avisos"] == 1
        and linha["recomendacoes"] == 4
        and linha["na_regiao"] >= MINIMO_NA_REGIAO_DO_CLIENTE
        and 0 < (linha["fator"] or 0) < 0.5
        for linha in linhas
    )
    detalhe = "; ".join(
        f"{x['perfil']}: soma {x['soma_pesos']}, penalidade {x['fator']}, região com {x['na_regiao']}"
        for x in linhas
    )
    return Resultado("Q5", "Pesos, filtros e penalidade da metodologia", passou, detalhe or "tabela vazia")


SQL_Q4 = """
select
  count(*) filter (where r.elegivel) as elegiveis,
  count(*) filter (where r.motivo_inelegibilidade = 'dados_insuficientes') as sem_dados,
  count(*) filter (where r.elegivel and (m.eh_capital or t.valor_texto = any (m.regioes_metropolitanas)))
    as proibidas,
  count(*) filter (where r.motivo_inelegibilidade = 'regiao_atual_do_cliente') as na_regiao
from gold.ranking_expansao r
join silver.dim_municipio m using (municipio_id)
cross join (select valor_texto from gold.metodologia_ranking
             where perfil = 'proximidade' and item_id = 'filtro_regiao_cliente') t
"""

# Censo 2022: 32.113.490 de 203.080.756 pessoas. Longe disso, faltou faixa de idade na soma.
PCT_60_MAIS_BRASIL = Decimal("15.8")
# Média do país no Censo 2022 (IBGE 10295). Com 1% de folga, pega a troca da média pela mediana (R$ 1.046)
# e até o recorte errado de sexo (homens R$ 1.678, mulheres R$ 1.603).
RENDA_BRASIL_REAIS = Decimal("1638")

SQL_Q6 = """
select min(i.pct_pop_60_mais) as minimo, max(i.pct_pop_60_mais) as maximo,
       count(*) filter (where r.elegivel and i.pct_pop_60_mais is null) as nulos,
       round(sum(i.pct_pop_60_mais * i.populacao_censo_2022)
             / nullif(sum(i.populacao_censo_2022), 0), 1) as brasil,
       round(sum(i.renda_mensal_por_pessoa_reais * i.populacao_censo_2022)
             / nullif(sum(i.populacao_censo_2022) filter (where i.renda_mensal_por_pessoa_reais is not null),
                      0)) as renda_brasil
from gold.indicadores_municipio i
join gold.ranking_expansao r using (municipio_id)
"""

SQL_Q7 = """
select min(nota_final) as minimo, max(nota_final) as maximo,
       count(*) filter (where elegivel and nota_final is null) as nulos,
       count(*) filter (where not elegivel and nota_final is not null) as sobrando
from gold.ranking_expansao
"""

# A gold cria linha para todo mês, mesmo sem dado: por isso a checagem olha os valores, não só as linhas.
# O IPCA do último mês fechado pode faltar, porque só sai perto do dia 10.
# As variações são refeitas procurando o mesmo mês do ano anterior, um caminho diferente do da carga.
SQL_Q9 = """
with hoje as (
  select date_trunc('month', now() at time zone 'America/Sao_Paulo') as mes_atual
),
meses as (
  select m.mes::date as ano_mes, m.mes < h.mes_atual as fechado,
         m.mes < h.mes_atual - interval '1 month' as ipca_ja_saiu
  from hoje h
  cross join generate_series(timestamp '2020-01-01', h.mes_atual, interval '1 month') as m (mes)
)
select
  count(*) as meses,
  count(*) filter (where c.ano_mes is null) as faltando,
  count(*) filter (
    where (m.fechado and (c.selic_meta_fim_mes is null or c.cambio_medio_mes is null))
       or (m.ipca_ja_saiu and (c.ipca_mensal is null or c.ipca_farma_mensal is null))
       or (m.ipca_ja_saiu and m.ano_mes >= date '2020-12-01'
           and (c.ipca_12m is null or c.ipca_farma_12m is null))
  ) as sem_dado,
  count(*) filter (
    where (m.fechado and a.ano_mes is not null and (
             abs(c.selic_var_12m_pp - (c.selic_meta_fim_mes - a.selic_meta_fim_mes)) <= 0.001
             and abs(c.cambio_var_12m_pct - 100 * (c.cambio_medio_mes - a.cambio_medio_mes)
                                                / a.cambio_medio_mes) <= 0.001) is not true)
       or abs(c.spread_farma_vs_geral_pp - (c.ipca_farma_12m - c.ipca_12m)) > 0.001
  ) as contas_erradas,
  (select max(s.data_referencia) from gold.momento_expansao s) as semaforo,
  (select h.mes_atual::date from hoje h) as mes_atual
from meses m
left join gold.contexto_macro c on c.ano_mes = m.ano_mes
left join gold.contexto_macro a on a.ano_mes = (m.ano_mes - interval '12 months')::date
"""
# Até o IPCA do mês passado sair, o semáforo mostra o mês anterior a ele.
MESES_DE_ATRASO_DO_SEMAFORO = 2

SQL_Q12 = """
select count(*) as com_censo,
       count(*) filter (where (area_km2 > 0 and densidade_hab_km2 > 0) is not true) as ruins
from gold.indicadores_municipio
where populacao_censo_2022 is not null
"""

# O IBGE também publica o acumulado em 12 meses. O de dezembro é o do ano: juntando os anos do período,
# tem que dar o mesmo que a conta da gold, que parte da variação mensal.
SQL_Q13 = """
with gold_ipca as (
  select min(ipca_acum_periodo_pct) as minimo, max(ipca_acum_periodo_pct) as maximo,
         count(*) filter (where ipca_acum_periodo_pct is null) as nulos,
         min(ano_pib_base) as ano_base, max(ano_pib) as ano_pib
  from gold.indicadores_municipio
)
select g.minimo, g.maximo, g.nulos,
       (select (exp(sum(ln(1 + m.valor / 100))) - 1) * 100
        from silver.fato_indicador_macro m
        where m.indicador_id = 'ipca_12m' and extract(month from m.data) = 12
          and extract(year from m.data) between g.ano_base + 1 and g.ano_pib) as oficial
from gold_ipca g
"""
TOLERANCIA_IPCA_PP = 0.1

# Refaz a nota por outro caminho: cada nota é ligada ao seu peso pelo nome do critério.
# A mediana do PIB por pessoa no estado também é refeita: o valor do meio, ou a média dos dois do meio.
SQL_Q14 = """
with notas as (
  select r.municipio_id, r.nota_base, v.criterio, v.valor, v.nota
  from gold.ranking_expansao r
  cross join lateral (values
    ('crescimento',    r.cresc_pop_aa_pct,     r.nota_crescimento),
    ('envelhecimento', r.pct_pop_60_mais,      r.nota_envelhecimento),
    ('renda',          r.renda_mensal_por_pessoa_reais, r.nota_renda),
    ('densidade',      r.densidade_hab_km2,    r.nota_densidade),
    ('escala',         r.populacao,            r.nota_escala)
  ) as v (criterio, valor, nota)
  where r.elegivel
),
bases as (
  select n.municipio_id, n.nota_base is distinct from sum(m.peso * n.nota) as errada
  from notas n
  left join gold.metodologia_ranking m on m.perfil = 'proximidade' and m.item_id = n.criterio
  group by n.municipio_id, n.nota_base
),
ordem as (
  -- Quem tem valor maior não pode ter nota menor.
  select n.nota < lag(n.nota) over (partition by n.criterio order by n.valor) as fora
  from notas n
),
fila as (
  select uf_sigla, pib_per_capita_reais as pib_pc,
         row_number() over (partition by uf_sigla order by pib_per_capita_reais) as lugar,
         count(*) over (partition by uf_sigla) as total
  from gold.indicadores_municipio
  where pib_per_capita_reais is not null
),
medianas as (
  select uf_sigla, avg(pib_pc) as pib_pc
  from fila
  where lugar in ((total + 1) / 2, (total + 2) / 2)
  group by uf_sigla
),
posicoes as (
  select posicao_nacional, posicao_uf,
         rank() over (order by nota_final desc, populacao desc) as nacional,
         rank() over (partition by uf_sigla order by nota_final desc, populacao desc) as na_uf
  from gold.ranking_expansao
  where elegivel
)
select
  count(*) as elegiveis,
  count(*) filter (where r.alerta_diluicao) as com_alerta,
  count(*) filter (
    where r.nota_final is distinct from round(r.nota_base * r.fator_penalidade, 1)
       or r.fator_penalidade is distinct from case when r.alerta_diluicao then 1 - t.fator else 1 end
  ) as finais_erradas,
  (select count(*) from bases b where b.errada) as bases_erradas,
  (select count(*) from ordem o where o.fora) as fora_de_ordem,
  (select count(*) from gold.indicadores_municipio i
    where i.alerta_diluicao is distinct from (i.cresc_pop_aa_pct > i.cresc_pib_real_aa_pct)
  ) as alertas_errados,
  (select count(*)
   from gold.indicadores_municipio i
   join gold.ranking_expansao g using (municipio_id)
   left join medianas d on d.uf_sigla = i.uf_sigla
   cross join (select valor_max from gold.metodologia_ranking
                where perfil = 'proximidade' and item_id = 'aviso_pib_atipico') a
   where i.pib_atipico is distinct from (i.pib_per_capita_reais / d.pib_pc > a.valor_max)
      or g.pib_atipico is distinct from i.pib_atipico
  ) as avisos_errados,
  (select count(*) from posicoes p
    where p.posicao_nacional is distinct from p.nacional or p.posicao_uf is distinct from p.na_uf
  ) as posicoes_erradas,
  count(*) filter (where r.versao_metodologia is distinct from t.versao) as outra_versao
from gold.ranking_expansao r
cross join (select fator, versao from gold.metodologia_ranking
             where perfil = 'proximidade' and item_id = 'penalidade_diluicao') t
where r.elegivel
"""

SQL_Q15 = """
select round(100.0 * count(*) filter (where alerta_diluicao) / nullif(count(*), 0), 1) as pct_alerta,
       count(*) filter (where posicao_sem_penalidade <= 10 and posicao_nacional > 10) as trocas
from gold.ranking_expansao
where elegivel
"""

# Confere a regra pelo avesso: ninguém repetido na região, e toda cidade pulada tem vizinha melhor na lista.
SQL_Q17 = """
with regra as (
  select max(valor_max) filter (where item_id = 'recomendacao_lojas')      as lojas,
         max(valor_max) filter (where item_id = 'recomendacao_por_regiao') as por_regiao
  from gold.metodologia_ranking
  where perfil = 'proximidade'
),
lista as (
  select * from gold.ranking_expansao where posicao_recomendada is not null
),
-- A leitura de cada mês refeita a partir do contexto_macro, com os limites do prd.md §5.6.
leituras as (
  select c.ano_mes,
         case when p.pontos >= 2 then 'Favorável'
              when p.pontos <= -2 then 'Cautela' else 'Neutro' end as leitura
  from gold.contexto_macro c
  join gold.contexto_macro a on a.ano_mes = (c.ano_mes - interval '3 months')::date
  cross join lateral (
    select case when c.selic_var_12m_pp <= -1 then 1 when c.selic_var_12m_pp >= 1 then -1 else 0 end
         + case when c.ipca_12m <= 4.5 then 1 when c.ipca_12m < a.ipca_12m then 0 else -1 end
         + case when c.cambio_var_12m_pct <= 0 then 1 when c.cambio_var_12m_pct <= 10 then 0 else -1 end
         + case when c.spread_farma_vs_geral_pp >= 0 then 1
                when c.spread_farma_vs_geral_pp >= -2 then 0 else -1 end as pontos
  ) p
  where c.mes_completo
    and num_nulls(c.selic_var_12m_pp, c.ipca_12m, a.ipca_12m, c.cambio_var_12m_pct,
                  c.spread_farma_vs_geral_pp) = 0
)
select
  g.lojas, g.por_regiao,
  (select count(*) from lista) as recomendadas,
  (select count(*) from lista l where not l.elegivel) as inelegiveis,
  (select count(*) from lista l
    where l.posicao_recomendada
          <> (select count(*) from lista o 
               where (o.posicao_nacional, o.municipio_id) <= (l.posicao_nacional, l.municipio_id))
  ) as fora_de_ordem,
  (select count(*) from (select 1 from lista l join silver.dim_municipio m using (municipio_id)
                         group by m.regiao_imediata_id having count(*) > g.por_regiao) x
  ) as regioes_repetidas,
  (select count(*)
   from gold.ranking_expansao r
   join silver.dim_municipio m using (municipio_id)
   where r.posicao_recomendada is null
     and r.posicao_nacional < (select max(l.posicao_nacional) from lista l)
     and (select count(*) from lista l join silver.dim_municipio n using (municipio_id)
          where n.regiao_imediata_id = m.regiao_imediata_id and l.posicao_nacional < r.posicao_nacional)
         < g.por_regiao
  ) as puladas_sem_motivo,
  (select count(*) from gold.ranking_expansao r join silver.dim_municipio m using (municipio_id)
    where (r.regiao_imediata_id, r.regiao_imediata_nome)
          is distinct from (m.regiao_imediata_id, m.regiao_imediata_nome)
  ) as regioes_divergentes,
  (select count(*) from gold.momento_expansao s
   left join leituras h on h.ano_mes = s.data_referencia
   left join leituras b on b.ano_mes = (s.data_referencia - interval '1 month')::date
   left join gold.metodologia_ranking t
     on t.perfil = 'proximidade'
    and t.item_id = case when h.leitura = 'Cautela' then 'ritmo_cautela'
                         when h.leitura = 'Favorável' and b.leitura = 'Favorável' then 'recomendacao_lojas'
                         else 'ritmo_neutro' end
    where s.data_referencia is distinct from (select max(l.ano_mes) from leituras l)
       or s.leitura_geral is distinct from h.leitura
       or s.leitura_mes_anterior is distinct from b.leitura
       or s.lojas_recomendadas_agora is distinct from t.valor_max
       or s.texto_explicativo not like '%' || t.valor_max::int || ' loja%'
  ) as ritmos_errados,
  (select max(s.lojas_recomendadas_agora) from gold.momento_expansao s) as agora
from regra g
"""


def checar_q4(engine: Engine) -> Resultado:
    """Quase toda cidade média tem os 5 critérios, e nenhuma fica na capital ou na região do cliente."""
    linha = db.executar_sql(engine, SQL_Q4)[0]
    total = linha["elegiveis"] + linha["sem_dados"]
    return Resultado(
        "Q4",
        "Cidades médias com os 5 critérios",
        linha["elegiveis"] > 0
        and linha["elegiveis"] >= 0.99 * total
        and linha["na_regiao"] > 0
        and linha["proibidas"] == 0,
        f"{linha['elegiveis']} de {total}, {linha['na_regiao']} fora por serem da região do cliente",
    )


def checar_q6(engine: Engine) -> Resultado:
    """Parcela de 60 anos ou mais possível em cada cidade, e ela e a renda certas no país."""
    x = db.executar_sql(engine, SQL_Q6)[0]
    passou = (
        x["minimo"] is not None
        and x["minimo"] >= 0
        and x["maximo"] <= 100
        and x["nulos"] == 0
        and abs(x["brasil"] - PCT_60_MAIS_BRASIL) <= 1
        and x["renda_brasil"] is not None
        and abs(x["renda_brasil"] / RENDA_BRASIL_REAIS - 1) <= Decimal("0.01")
    )
    detalhe = f"Brasil {x['brasil']}% e R$ {x['renda_brasil']} por mês, {x['nulos']} nulos"
    return Resultado("Q6", "População de 60 anos ou mais e renda", passou, detalhe)


def checar_q7(engine: Engine) -> Resultado:
    """Toda elegível tem nota, e só elas."""
    x = db.executar_sql(engine, SQL_Q7)[0]
    passou = (
        x["minimo"] is not None
        and x["minimo"] >= 0
        and x["maximo"] <= 100
        and x["nulos"] == 0
        and x["sobrando"] == 0
    )
    return Resultado("Q7", "Nota final", passou, f"de {x['minimo']} a {x['maximo']}, {x['nulos']} nulas")


def checar_q9(engine: Engine) -> Resultado:
    """Todo mês desde janeiro de 2020 com dado e contas certas, e semáforo em dia."""
    x = db.executar_sql(engine, SQL_Q9)[0]
    problemas = [
        f"{x[chave]} {texto}"
        for chave, texto in (
            ("faltando", "faltando"),
            ("sem_dado", "sem dado"),
            ("contas_erradas", "com conta errada"),
        )
        if x[chave]
    ]
    if x["semaforo"] is None:
        problemas.append("sem semáforo")
    else:
        atraso = 12 * (x["mes_atual"].year - x["semaforo"].year) + x["mes_atual"].month - x["semaforo"].month
        if atraso > MESES_DE_ATRASO_DO_SEMAFORO:
            problemas.append(f"semáforo parado em {x['semaforo']:%m/%Y}")
    detalhe = "; ".join(problemas) or f"{x['meses']} meses, semáforo de {x['semaforo']:%m/%Y}"
    return Resultado("Q9", "Contexto macro e semáforo em dia", not problemas, detalhe)


def checar_q12(engine: Engine) -> Resultado:
    """Área e densidade positivas onde houve Censo."""
    x = db.executar_sql(engine, SQL_Q12)[0]
    passou = x["com_censo"] >= MINIMO_DE_MUNICIPIOS and x["ruins"] == 0
    return Resultado(
        "Q12", "Área e densidade", passou, f"{x['com_censo']} municípios, {x['ruins']} com problema"
    )


def checar_q13(engine: Engine) -> Resultado:
    """O IPCA do período é um só e bate com o acumulado que o IBGE publica."""
    nome = "IPCA do período do PIB"
    x = db.executar_sql(engine, SQL_Q13)[0]
    if x["minimo"] is None or x["oficial"] is None:
        return Resultado("Q13", nome, False, "sem dados")
    unico = x["minimo"] == x["maximo"] and x["nulos"] == 0
    passou = unico and abs(x["minimo"] - x["oficial"]) <= TOLERANCIA_IPCA_PP
    return Resultado("Q13", nome, passou, f"gold {x['minimo']:.2f}%, oficial {x['oficial']:.2f}%")


def checar_q14(engine: Engine) -> Resultado:
    """As notas saem dos pesos da metodologia, e o desconto só existe com alerta."""
    nome = "Notas, alerta e penalidade"
    x = db.executar_sql(engine, SQL_Q14)[0]
    if not x["elegiveis"]:
        return Resultado("Q14", nome, False, "sem dados")
    problemas = [
        f"{x[chave]} {texto}"
        for chave, texto in (
            ("bases_erradas", "notas base erradas"),
            ("finais_erradas", "notas finais erradas"),
            ("fora_de_ordem", "notas fora de ordem"),
            ("alertas_errados", "alertas errados"),
            ("avisos_errados", "avisos de PIB atípico errados"),
            ("posicoes_erradas", "posições que não batem com a nota"),
            ("outra_versao", "calculadas com outra versão da metodologia: recarregue a gold"),
        )
        if x[chave]
    ]
    detalhe = "; ".join(problemas) or f"{x['elegiveis']} conferidas, {x['com_alerta']} com alerta"
    return Resultado("Q14", nome, not problemas, detalhe)


def checar_q15(engine: Engine) -> Resultado:
    """Só informa: se o alerta pegar gente demais ou de menos, o squad revisa (PRD §5.3)."""
    x = db.executar_sql(engine, SQL_Q15)[0]
    pct, trocas = x["pct_alerta"], x["trocas"]
    revisar = pct is None or not 5 <= pct <= 60 or trocas > 3
    detalhe = f"{pct}% das elegíveis com alerta, penalidade tira {trocas} do Top 10"
    return Resultado("Q15", "Alcance do alerta", True, detalhe + (": REVISAR COM O SQUAD" if revisar else ""))


def checar_q17(engine: Engine) -> Resultado:
    """O Top 5 recomendado não repete região nem pula ninguém à toa, e o ritmo segue o semáforo."""
    x = db.executar_sql(engine, SQL_Q17)[0]
    problemas = [
        f"{x[chave]} {texto}"
        for chave, texto in (
            ("inelegiveis", "inelegíveis"),
            ("fora_de_ordem", "fora de ordem"),
            ("regioes_repetidas", "regiões repetidas"),
            ("puladas_sem_motivo", "puladas sem motivo"),
            ("regioes_divergentes", "com região diferente da silver"),
            ("ritmos_errados", "ritmo de abertura diferente da leitura do semáforo"),
        )
        if x[chave]
    ]
    if not x["lojas"] or x["recomendadas"] != x["lojas"]:
        problemas.append(f"{x['recomendadas']} cidades para {x['lojas'] or 0} lojas")
    detalhe = (
        "; ".join(problemas)
        or f"{x['recomendadas']} cidades, no máximo {x['por_regiao']} por região, abrir {x['agora']} agora"
    )
    return Resultado("Q17", "Top 5 recomendado e ritmo", not problemas, detalhe)


# A gold só é recarregada se estas passarem: dado ruim na silver não chega à tela do cliente.
ANTES_DA_GOLD: list[Callable[[Engine], Resultado]] = [
    checar_q1,
    checar_q2,
    checar_q3,
    checar_q5,
    checar_q8,
    checar_q10,
    checar_q16,
]
DEPOIS_DA_GOLD: list[Callable[[Engine], Resultado]] = [
    checar_q4,
    checar_q6,
    checar_q7,
    checar_q9,
    checar_q12,
    checar_q13,
    checar_q14,
    checar_q15,
    checar_q17,
]


def validar(engine: Engine, checagens: list[Callable[[Engine], Resultado]]) -> int:
    """Roda as checagens pedidas. Devolve 1 se alguma falhar."""
    print("\nChecagens:")
    resultados = [checar(engine) for checar in checagens]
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
        return validar(db.criar_engine(alvo), ANTES_DA_GOLD + DEPOIS_DA_GOLD)

    return executar_cli(rodar)


if __name__ == "__main__":
    sys.exit(main())
