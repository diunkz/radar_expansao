-- Carga da gold a partir da silver (spec §6). Uso: select * from gold.fn_carregar_gold();
--
-- Recarrega 4 tabelas numa transação só: quem lê vê a versão antiga ou a nova, nunca a metade.
-- A gold.metodologia_ranking não é tocada: dela saem os pesos, os filtros e a penalidade.
create or replace function gold.fn_carregar_gold()
returns table (etapa text, linhas bigint)
language plpgsql
set search_path = ''
as $$
declare
  -- Limites do semáforo (prd.md §5.6).
  c_juros_pp            constant numeric := 1.0;    -- queda ou alta da Selic em 12 meses, em p.p.
  c_teto_inflacao       constant numeric := 4.5;    -- teto da meta, em %
  c_alta_cambio_pct     constant numeric := 10.0;   -- alta do dólar em 12 meses, em %
  c_margem_pp           constant numeric := -2.0;   -- remédio abaixo da inflação geral, em p.p.
  c_anos_crescimento    constant int     := 4;      -- janela do crescimento do PIB (D-12)

  v_mes_atual   constant date := date_trunc('month', now() at time zone 'America/Sao_Paulo')::date;
  v_ano_pop     smallint;
  v_ano_censo   smallint;
  v_ano_pib     smallint;
  v_ano_renda   smallint;
  v_ano_base    smallint;
  v_ano_depois  smallint;   -- primeira estimativa depois do PIB, para a população do ano do PIB
  v_meses_ipca  bigint;
  v_ipca        numeric;
  v_pib_atipico numeric;    -- quantas vezes a mediana do estado
  v_lojas       int;        -- cidades na recomendação
  v_por_regiao  int;        -- máximo delas na mesma região imediata
  v_neutro      int;        -- total de lojas do plano em cada leitura, com as já abertas; em Favorável confirmado, v_lojas
  v_cautela     int;
begin
  perform pg_advisory_xact_lock(hashtext('gold.fn_carregar_gold'));

  -- Os anos vêm do dado, nunca fixos no código.
  select max(f.ano) filter (where f.indicador_id = 'populacao_estimada'),
         max(f.ano) filter (where f.indicador_id = 'populacao_censo'),
         max(f.ano) filter (where f.indicador_id = 'pib_mil_reais'),
         max(f.ano) filter (where f.indicador_id = 'renda_mensal_por_pessoa_censo')
    into v_ano_pop, v_ano_censo, v_ano_pib, v_ano_renda
  from silver.fato_indicador_municipal f
  where f.valor is not null;
  if v_ano_pop is null or v_ano_censo is null or v_ano_pib is null or v_ano_renda is null then
    raise exception 'A silver não tem população, Censo, PIB ou renda. Rode a carga completa (--modo backfill).';
  end if;
  v_ano_base := v_ano_pib - c_anos_crescimento;
  select min(f.ano) into v_ano_depois
  from silver.fato_indicador_municipal f
  where f.indicador_id = 'populacao_estimada' and f.ano > v_ano_pib and f.valor is not null;

  -- Inflação do período do PIB. Faltando um mês, o alerta de diluição sumiria sem aviso: melhor parar.
  select count(m.valor), (exp(sum(ln(1 + m.valor / 100))) - 1) * 100
    into v_meses_ipca, v_ipca
  from silver.fato_indicador_macro m
  where m.indicador_id = 'ipca_mensal'
    and extract(year from m.data) between v_ano_base + 1 and v_ano_pib;
  if v_meses_ipca <> c_anos_crescimento * 12 then
    raise exception 'IPCA incompleto de % a %: % meses.', v_ano_base + 1, v_ano_pib, v_meses_ipca;
  end if;

  -- Sem um peso, as notas sairiam vazias; sem a faixa de população, toda cidade pequena entraria.
  if exists (
       select 1
       from unnest(array['proximidade', 'pesos_iguais']) as p (perfil)
       cross join unnest(array['crescimento', 'envelhecimento', 'renda', 'densidade', 'escala']) as c (item_id)
       left join gold.metodologia_ranking t on t.perfil = p.perfil and t.item_id = c.item_id
       where t.peso is null)
     or not exists (
       select 1 from gold.metodologia_ranking t
       where t.perfil = 'proximidade' and t.item_id = 'filtro_populacao' and t.valor_min < t.valor_max)
     or not exists (
       select 1 from gold.metodologia_ranking t
       where t.perfil = 'proximidade' and t.item_id = 'penalidade_diluicao' and t.fator is not null)
  then
    raise exception 'A gold.metodologia_ranking está sem peso, faixa de população ou penalidade.';
  end if;
  select t.valor_max into v_pib_atipico from gold.metodologia_ranking t
  where t.perfil = 'proximidade' and t.item_id = 'aviso_pib_atipico';
  if v_pib_atipico is null then
    raise exception 'A gold.metodologia_ranking está sem o limite do aviso de PIB atípico.';
  end if;
  select max(t.valor_max) filter (where t.item_id = 'recomendacao_lojas'),
         max(t.valor_max) filter (where t.item_id = 'recomendacao_por_regiao'),
         max(t.valor_max) filter (where t.item_id = 'ritmo_neutro'),
         max(t.valor_max) filter (where t.item_id = 'ritmo_cautela')
    into v_lojas, v_por_regiao, v_neutro, v_cautela
  from gold.metodologia_ranking t
  where t.perfil = 'proximidade';
  if v_lojas is null or v_por_regiao is null then
    raise exception 'A gold.metodologia_ranking está sem o número de lojas ou o limite por região da recomendação.';
  end if;
  -- A leitura pior nunca pode mandar abrir mais lojas que a melhor.
  if (v_cautela >= 1 and v_cautela <= v_neutro and v_neutro <= v_lojas) is not true then
    raise exception 'O ritmo de abertura em gold.metodologia_ranking está ausente ou fora de ordem.';
  end if;
  -- Nome de região escrito errado não excluiria ninguém, e o ranking sairia sem avisar.
  if not exists (
       select 1
       from gold.metodologia_ranking t
       join silver.dim_municipio m on t.valor_texto = any (m.regioes_metropolitanas)
       where t.perfil = 'proximidade' and t.item_id = 'filtro_regiao_cliente' and not m.eh_capital)
  then
    raise exception 'A região do cliente em gold.metodologia_ranking não existe na lista do IBGE.';
  end if;

  truncate gold.indicadores_municipio, gold.ranking_expansao, gold.contexto_macro, gold.momento_expansao;

  -- ------------------------------------------------------------------------------------------------
  etapa := 'indicadores_municipio';
  with valores as (
    -- Uma linha por município, com cada indicador no ano certo.
    select
      f.municipio_id,
      max(f.valor) filter (where f.indicador_id = 'populacao_estimada' and f.ano = v_ano_pop)      as populacao,
      max(f.valor) filter (where f.indicador_id = 'populacao_estimada' and f.ano = v_ano_pib)      as populacao_ano_pib,
      max(f.valor) filter (where f.indicador_id = 'populacao_estimada' and f.ano = v_ano_depois)   as populacao_depois,
      max(f.valor) filter (where f.indicador_id = 'populacao_censo' and f.ano = v_ano_censo)       as censo,
      max(f.valor) filter (where f.indicador_id = 'populacao_60_mais_censo' and f.ano = v_ano_censo) as idosos,
      max(f.valor) filter (where f.indicador_id = 'area_km2' and f.ano = v_ano_censo)              as area,
      max(f.valor) filter (where f.indicador_id = 'pib_mil_reais' and f.ano = v_ano_pib)           as pib,
      max(f.valor) filter (where f.indicador_id = 'pib_mil_reais' and f.ano = v_ano_base)          as pib_base,
      max(f.valor) filter (where f.indicador_id = 'renda_mensal_por_pessoa_censo' and f.ano = v_ano_renda) as renda
    from silver.fato_indicador_municipal f
    group by f.municipio_id
  ),
  contas as (
    select
      v.*,
      (power(v.populacao / nullif(v.censo, 0), 1.0 / nullif(v_ano_pop - v_ano_censo, 0)) - 1) * 100 as cresc_pop_aa,
      -- D-04: população do mesmo ano do PIB. Sem estimativa nem Censo no ano, ela é calculada entre o
      -- Censo e a estimativa seguinte, crescendo à mesma taxa todo ano.
      case
        when v.populacao_ano_pib is not null then v.populacao_ano_pib
        when v_ano_pib = v_ano_censo then v.censo
        when v_ano_pib > v_ano_censo then
          v.censo * power(v.populacao_depois / nullif(v.censo, 0),
                          (v_ano_pib - v_ano_censo)::numeric / nullif(v_ano_depois - v_ano_censo, 0))
      end as populacao_ref_pib,
      -- D-12: PIB sem a inflação. PIB municipal pode ser negativo, e aí não há taxa de crescimento.
      case when v.pib > 0 and v.pib_base > 0 then
        (power(v.pib / v.pib_base / (1 + v_ipca / 100), 1.0 / c_anos_crescimento) - 1) * 100
      end as cresc_pib_real_aa
    from valores v
  ),
  por_pessoa as (
    select c.municipio_id, c.pib * 1000 / nullif(c.populacao_ref_pib, 0) as pib_pc
    from contas c
  ),
  medianas as (
    select m.uf_id, percentile_cont(0.5) within group (order by p.pib_pc)::numeric as pib_pc
    from por_pessoa p
    join silver.dim_municipio m on m.municipio_id = p.municipio_id
    group by m.uf_id
  ),
  gravadas as (
    insert into gold.indicadores_municipio
      (municipio_id, municipio_nome, uf_sigla, uf_nome, regiao_nome, eh_capital,
       ano_populacao, populacao, populacao_censo_2022, cresc_pop_aa_pct, cresc_pop_total_pct,
       area_km2, densidade_hab_km2,
       ano_pib, pib_mil_reais, populacao_ref_pib, pib_per_capita_reais, pib_pc_vs_media_uf,
       ano_pib_base, pib_mil_reais_base, ipca_acum_periodo_pct, cresc_pib_real_aa_pct,
       alerta_diluicao, pct_pop_60_mais, faixa_populacional,
       ano_renda, renda_mensal_por_pessoa_reais, pib_pc_vs_mediana_uf, pib_atipico)
    select
      m.municipio_id, m.municipio_nome, u.uf_sigla, u.uf_nome, r.regiao_nome, m.eh_capital,
      v_ano_pop, c.populacao, c.censo, c.cresc_pop_aa, (c.populacao / nullif(c.censo, 0) - 1) * 100,
      c.area, c.populacao / nullif(c.area, 0),
      v_ano_pib, c.pib, c.populacao_ref_pib, p.pib_pc,
      p.pib_pc / nullif(avg(p.pib_pc) over (partition by u.uf_id), 0),
      v_ano_base, c.pib_base, v_ipca, c.cresc_pib_real_aa,
      c.cresc_pop_aa > c.cresc_pib_real_aa,   -- nulo se faltar um dos dois
      c.idosos / nullif(c.censo, 0) * 100,
      case
        when c.populacao <  50000  then '<50 mil'
        when c.populacao <  100000 then '50–100 mil'
        when c.populacao <  250000 then '100–250 mil'
        when c.populacao <= 500000 then '250–500 mil'
        when c.populacao >  500000 then '>500 mil'
      end,
      v_ano_renda, c.renda, p.pib_pc / nullif(d.pib_pc, 0), p.pib_pc / nullif(d.pib_pc, 0) > v_pib_atipico
    from silver.dim_municipio m
    join silver.dim_uf u on u.uf_id = m.uf_id
    join silver.dim_regiao r on r.regiao_id = u.regiao_id
    left join contas c on c.municipio_id = m.municipio_id
    left join por_pessoa p on p.municipio_id = m.municipio_id
    left join medianas d on d.uf_id = m.uf_id
    returning 1
  )
  select count(*) into linhas from gravadas;
  return next;

  -- ------------------------------------------------------------------------------------------------
  etapa := 'ranking_expansao';
  with pesos as (
    select
      t.perfil,
      max(t.peso) filter (where t.item_id = 'crescimento')    as crescimento,
      max(t.peso) filter (where t.item_id = 'envelhecimento') as envelhecimento,
      max(t.peso) filter (where t.item_id = 'renda')          as renda,
      max(t.peso) filter (where t.item_id = 'densidade')      as densidade,
      max(t.peso) filter (where t.item_id = 'escala')         as escala
    from gold.metodologia_ranking t
    group by t.perfil
  ),
  regra as (
    -- Filtros, penalidade e versão do perfil oficial.
    select
      max(t.valor_min) filter (where t.item_id = 'filtro_populacao')  as populacao_min,
      max(t.valor_max) filter (where t.item_id = 'filtro_populacao')  as populacao_max,
      max(t.fator)     filter (where t.item_id = 'penalidade_diluicao') as penalidade,
      max(t.valor_texto) filter (where t.item_id = 'filtro_regiao_cliente') as regiao_do_cliente,
      max(t.versao)                                                   as versao
    from gold.metodologia_ranking t
    where t.perfil = 'proximidade'
  ),
  avaliadas as (
    -- Vale o primeiro motivo que falhar. O alerta de diluição não tira ninguém do ranking.
    select
      i.*, g.penalidade, g.versao, m.regiao_imediata_id, m.regiao_imediata_nome,
      case
        when i.eh_capital then 'capital'
        when g.regiao_do_cliente = any (m.regioes_metropolitanas) then 'regiao_atual_do_cliente'
        when i.populacao < g.populacao_min or i.populacao > g.populacao_max then 'fora_da_faixa'
        when i.cresc_pop_aa_pct is null or i.pct_pop_60_mais is null or i.renda_mensal_por_pessoa_reais is null
          or i.densidade_hab_km2 is null or i.populacao is null then 'dados_insuficientes'
      end as motivo
    from gold.indicadores_municipio i
    join silver.dim_municipio m on m.municipio_id = i.municipio_id
    cross join regra g
  ),
  notas as (
    -- Nota de 0 a 100 pela posição entre as elegíveis.
    select
      a.municipio_id, a.uf_sigla, a.regiao_imediata_id, a.populacao,
      round((100 * percent_rank() over (order by a.cresc_pop_aa_pct))::numeric, 1)     as crescimento,
      round((100 * percent_rank() over (order by a.pct_pop_60_mais))::numeric, 1)      as envelhecimento,
      round((100 * percent_rank() over (order by a.renda_mensal_por_pessoa_reais))::numeric, 1) as renda,
      round((100 * percent_rank() over (order by a.densidade_hab_km2))::numeric, 1)    as densidade,
      round((100 * percent_rank() over (order by a.populacao))::numeric, 1)            as escala,
      case when a.alerta_diluicao then 1 - a.penalidade else 1 end                     as fator
    from avaliadas a
    where a.motivo is null
  ),
  bases as (
    -- Sem arredondar: só a nota final é arredondada.
    select
      n.*,
      o.crescimento * n.crescimento + o.envelhecimento * n.envelhecimento + o.renda * n.renda
        + o.densidade * n.densidade + o.escala * n.escala as base_oficial,
      q.crescimento * n.crescimento + q.envelhecimento * n.envelhecimento + q.renda * n.renda
        + q.densidade * n.densidade + q.escala * n.escala as base_iguais
    from notas n
    join pesos o on o.perfil = 'proximidade'
    join pesos q on q.perfil = 'pesos_iguais'
  ),
  posicoes as (
    -- As quatro posições usam a mesma regra: nota com 1 casa e, no empate, a cidade maior.
    select
      b.*,
      round(b.base_oficial * b.fator, 1) as nota_final,
      rank() over (order by round(b.base_oficial * b.fator, 1) desc, b.populacao desc) as nacional,
      rank() over (partition by b.uf_sigla
                   order by round(b.base_oficial * b.fator, 1) desc, b.populacao desc) as na_uf,
      rank() over (order by round(b.base_iguais * b.fator, 1) desc, b.populacao desc)  as com_pesos_iguais,
      rank() over (order by round(b.base_oficial, 1) desc, b.populacao desc)           as sem_penalidade
    from bases b
  ),
  por_regiao as (
    select
      p.municipio_id, p.nacional,
      row_number() over (partition by p.regiao_imediata_id order by p.nacional, p.municipio_id)
        as lugar_na_regiao
    from posicoes p
  ),
  recomendadas as (
    -- Desce o ranking e pula a cidade quando a região imediata dela já completou o limite.
    select v.municipio_id, row_number() over (order by v.nacional, v.municipio_id) as posicao
    from por_regiao v
    where v.lugar_na_regiao <= v_por_regiao
  ),
  gravadas as (
    insert into gold.ranking_expansao
      (municipio_id, municipio_nome, uf_sigla, regiao_nome, elegivel, motivo_inelegibilidade,
       nota_crescimento, nota_envelhecimento, nota_renda, nota_densidade, nota_escala,
       nota_base, fator_penalidade, nota_final,
       posicao_nacional, posicao_uf, posicao_pesos_iguais, posicao_sem_penalidade,
       populacao, cresc_pop_aa_pct, pct_pop_60_mais, pib_per_capita_reais, densidade_hab_km2,
       alerta_diluicao, versao_metodologia, renda_mensal_por_pessoa_reais, pib_atipico,
       regiao_imediata_id, regiao_imediata_nome, posicao_recomendada)
    select
      a.municipio_id, a.municipio_nome, a.uf_sigla, a.regiao_nome, a.motivo is null, a.motivo,
      p.crescimento, p.envelhecimento, p.renda, p.densidade, p.escala,
      p.base_oficial, p.fator, p.nota_final,
      p.nacional, p.na_uf, p.com_pesos_iguais, p.sem_penalidade,
      a.populacao, a.cresc_pop_aa_pct, a.pct_pop_60_mais, a.pib_per_capita_reais, a.densidade_hab_km2,
      a.alerta_diluicao, a.versao, a.renda_mensal_por_pessoa_reais, a.pib_atipico,
      a.regiao_imediata_id, a.regiao_imediata_nome, c.posicao
    from avaliadas a
    left join posicoes p on p.municipio_id = a.municipio_id
    left join recomendadas c on c.municipio_id = a.municipio_id and c.posicao <= v_lojas
    returning 1
  )
  select count(*) into linhas from gravadas;
  -- O erro desfaz a carga inteira: quem usa o app continua com a versão anterior.
  if not exists (select 1 from gold.ranking_expansao r where r.elegivel)
     or exists (select 1 from gold.ranking_expansao r where r.elegivel and r.nota_final is null) then
    raise exception 'O ranking ficou vazio ou com cidade sem nota. Confira a silver e a metodologia.';
  end if;
  if exists (select 1 from gold.ranking_expansao r where r.elegivel and r.regiao_imediata_id is null) then
    raise exception 'Há cidade elegível sem região imediata. Rode a carga da silver.';
  end if;
  if (select count(r.posicao_recomendada) from gold.ranking_expansao r) <> v_lojas then
    raise exception 'Não há regiões para recomendar % cidades. Confira os itens recomendacao_* da metodologia.', v_lojas;
  end if;
  return next;

  -- ------------------------------------------------------------------------------------------------
  etapa := 'contexto_macro';
  with diario as (
    select date_trunc('month', m.data)::date as ano_mes, m.indicador_id, m.data, m.valor
    from silver.fato_indicador_macro m
    where m.valor is not null
  ),
  por_mes as (
    select
      d.ano_mes,
      (array_agg(d.valor order by d.data desc) filter (where d.indicador_id = 'selic_meta'))[1]        as selic,
      avg(d.valor) filter (where d.indicador_id = 'cambio_usd_compra')                                 as cambio_medio,
      (array_agg(d.valor order by d.data desc) filter (where d.indicador_id = 'cambio_usd_compra'))[1] as cambio_fim,
      max(d.valor) filter (where d.indicador_id = 'ipca_mensal')       as ipca_mensal,
      max(d.valor) filter (where d.indicador_id = 'ipca_12m')          as ipca_12m,
      max(d.valor) filter (where d.indicador_id = 'ipca_farma_mensal') as farma_mensal,
      max(d.valor) filter (where d.indicador_id = 'ipca_farma_12m')    as farma_12m
    from diario d
    group by d.ano_mes
  ),
  meses as (
    -- Todo mês tem linha, mesmo sem dado: assim "12 linhas atrás" é sempre 12 meses atrás.
    select g.mes::date as ano_mes
    from generate_series((select min(d.ano_mes) from diario d)::timestamp, v_mes_atual::timestamp,
                         interval '1 month') as g (mes)
  ),
  gravadas as (
    insert into gold.contexto_macro
      (ano_mes, selic_meta_fim_mes, selic_var_12m_pp, cambio_medio_mes, cambio_fim_mes, cambio_var_12m_pct,
       ipca_mensal, ipca_12m, ipca_farma_mensal, ipca_farma_12m, spread_farma_vs_geral_pp, mes_completo)
    select
      s.ano_mes,
      p.selic, p.selic - lag(p.selic, 12) over (order by s.ano_mes),
      p.cambio_medio, p.cambio_fim,
      (p.cambio_medio / lag(p.cambio_medio, 12) over (order by s.ano_mes) - 1) * 100,
      p.ipca_mensal, p.ipca_12m, p.farma_mensal, p.farma_12m, p.farma_12m - p.ipca_12m,
      s.ano_mes < v_mes_atual
    from meses s
    left join por_mes p on p.ano_mes = s.ano_mes
    returning 1
  )
  select count(*) into linhas from gravadas;
  return next;

  -- ------------------------------------------------------------------------------------------------
  etapa := 'momento_expansao';
  with historico as (
    select c.*, lag(c.ipca_12m, 3) over (order by c.ano_mes) as ipca_3m_antes
    from gold.contexto_macro c
  ),
  validos as (
    -- Meses fechados com tudo o que os 4 sinais precisam.
    select * from historico h
    where h.mes_completo and h.selic_var_12m_pp is not null and h.cambio_var_12m_pct is not null
      and h.ipca_12m is not null and h.ipca_3m_antes is not null and h.spread_farma_vs_geral_pp is not null
  ),
  sinais as (
    select
      r.*,
      case when r.selic_var_12m_pp <= -c_juros_pp then 'verde'
           when r.selic_var_12m_pp >=  c_juros_pp then 'vermelho' else 'amarelo' end as juros,
      case when r.ipca_12m <= c_teto_inflacao then 'verde'
           when r.ipca_12m < r.ipca_3m_antes  then 'amarelo' else 'vermelho' end     as inflacao,
      case when r.cambio_var_12m_pct <= 0                 then 'verde'
           when r.cambio_var_12m_pct <= c_alta_cambio_pct then 'amarelo' else 'vermelho' end as cambio,
      case when r.spread_farma_vs_geral_pp >= 0           then 'verde'
           when r.spread_farma_vs_geral_pp >= c_margem_pp then 'amarelo' else 'vermelho' end as margem
    from validos r
  ),
  pontos as (
    select
      s.*,
      (select sum(case cor when 'verde' then 1 when 'vermelho' then -1 else 0 end)
       from unnest(array[s.juros, s.inflacao, s.cambio, s.margem]) cor)::smallint as pontuacao
    from sinais s
  ),
  leituras as (
    select
      p.*,
      case when p.pontuacao >= 2 then 'Favorável' when p.pontuacao <= -2 then 'Cautela' else 'Neutro' end as leitura,
      -- Números no formato brasileiro, para a frase.
      replace(to_char(p.selic_meta_fim_mes, 'FM990.00'), '.', ',')            as t_selic,
      translate(to_char(p.selic_var_12m_pp, 'FMSG990.00'), '.-', ',−')        as t_selic_var,
      translate(to_char(p.ipca_12m, 'FM990.00'), '.-', ',−')                  as t_ipca,
      replace(to_char(c_teto_inflacao, 'FM990.0'), '.', ',')                  as t_teto,
      translate(to_char(p.ipca_farma_12m, 'FM990.00'), '.-', ',−')            as t_farma,
      replace(to_char(abs(p.spread_farma_vs_geral_pp), 'FM990.00'), '.', ',') as t_spread,
      replace(to_char(p.cambio_medio_mes, 'FM990.00'), '.', ',')              as t_dolar,
      translate(to_char(p.cambio_var_12m_pct, 'FMSG990.0'), '.-', ',−')       as t_dolar_var
    from pontos p
  ),
  atual as (
    -- O mês mais recente e a leitura do mês logo antes dele, pelo calendário: um mês sem dado fica vazio.
    -- Cautela vale na hora; Favorável só libera todas as lojas no 2º mês seguido (prd.md §5.6).
    select
      l.*,
      a.leitura as leitura_anterior,
      case when l.leitura = 'Cautela' then v_cautela
           when l.leitura = 'Favorável' and a.leitura = 'Favorável' then v_lojas
           else v_neutro end as lojas
    from leituras l
    left join leituras a on a.ano_mes = (l.ano_mes - interval '1 month')::date
    order by l.ano_mes desc
    limit 1
  ),
  frases as (
    select l.*, l.lojas || case when l.lojas = 1 then ' loja' else ' lojas' end as t_lojas
    from atual l
  ),
  gravadas as (
    insert into gold.momento_expansao
      (data_referencia, sinal_juros, sinal_inflacao, sinal_cambio, sinal_margem, pontuacao, leitura_geral,
       leitura_mes_anterior, lojas_recomendadas_agora, texto_explicativo)
    select
      l.ano_mes, l.juros, l.inflacao, l.cambio, l.margem, l.pontuacao, l.leitura, l.leitura_anterior, l.lojas,
      'Selic em ' || l.t_selic || '% ao ano (' || l.t_selic_var || ' p.p. em 12 meses): '
      || case l.juros when 'verde'    then 'crédito mais barato que há um ano'
                      when 'vermelho' then 'crédito mais caro que há um ano'
                      else 'crédito parecido com o de um ano atrás' end
      || '. Compare o retorno da loja com o de um título público, que rende perto disso. '
      || 'Inflação de ' || l.t_ipca || '% em 12 meses, '
      || case l.inflacao when 'verde'   then 'dentro do teto da meta (' || l.t_teto || '%)'
                         when 'amarelo' then 'acima do teto da meta (' || l.t_teto || '%), mas perdendo força'
                         else 'acima do teto da meta (' || l.t_teto || '%) e sem perder força' end
      || '. Preço dos remédios: ' || l.t_farma || '% em 12 meses, '
      || case when l.margem = 'verde' then 'igual ou acima da inflação geral: o preço acompanha o custo'
              else l.t_spread || ' p.p. abaixo da inflação geral: o custo sobe mais que o preço' end
      || '. Dólar médio de R$ ' || l.t_dolar || ' (' || l.t_dolar_var || '% em 12 meses): '
      || case l.cambio when 'verde'    then 'insumo importado não ficou mais caro'
                       when 'vermelho' then 'insumo importado bem mais caro'
                       else 'insumo importado um pouco mais caro' end
      || '. Leitura: ' || l.leitura || ' — '
      || case
           when l.leitura = 'Favorável' and l.lojas < v_lojas then
             'o cenário é bom, mas só vale acelerar após 2 meses seguidos. Por enquanto, ter '
             || l.t_lojas || ' no total do plano, contando as já abertas: as primeiras da lista recomendada. '
             || 'Se a próxima leitura mensal também for Favorável, o total sobe para ' || v_lojas || '.'
           when l.leitura = 'Favorável' then
             'acelerar: abrir as ' || l.t_lojas || ' do plano, contando as já abertas, na ordem da lista recomendada.'
           when l.leitura = 'Cautela' then
             'segurar o caixa: no máximo ' || l.t_lojas || ' no total do plano, contando as já abertas, ou nenhuma. '
             || 'Se já abriu alguma, não abrir outra agora; se não, só a 1ª da lista recomendada. '
             || 'A lista fica como prioridade para quando o cenário melhorar.'
           else 'ter ' || l.t_lojas || ' no total do plano, contando as já abertas: as primeiras da lista '
                || 'recomendada. Reavaliar no 2º semestre.'
         end
    from frases l
    returning 1
  )
  select count(*) into linhas from gravadas;
  if linhas = 0 then
    raise exception 'Nenhum mês fechado tem Selic, dólar, IPCA e IPCA farma para montar o semáforo.';
  end if;
  return next;
end;
$$;

comment on column gold.momento_expansao.lojas_recomendadas_agora is
  'Total de lojas do plano do cliente nesta leitura, incluindo as que já abriram (prd.md §5.6). Em Cautela é 1, e pode ser nenhuma. Quais: posicao_recomendada <= este número';

-- O app_leitura usa o schema gold, mas só para ler: não pode disparar a carga.
revoke execute on function gold.fn_carregar_gold() from public;
