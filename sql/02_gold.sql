-- Sem chave estrangeira para a silver: silver.atualizar() precisa poder reconstruí-la.
create table if not exists gold.indicadores_municipio (
    municipio_id int primary key,
    municipio text not null,
    estado_sigla text not null,
    estado text not null,
    regiao text not null,
    populacao numeric,
    ano_populacao int,
    pib_mil_reais numeric,
    ano_pib int,
    pib_per_capita numeric,
    ano_populacao_pib int,
    pib_per_capita_uf numeric,
    acima_media_uf boolean,
    populacao_inicial numeric,
    ano_inicial int,
    crescimento_pct numeric,
    elegivel boolean not null,
    motivo_exclusao text,
    atualizado_em timestamptz not null
);

create table if not exists gold.ranking_expansao (
    posicao int not null unique,
    municipio_id int primary key,
    municipio text not null,
    estado_sigla text not null,
    regiao text not null,
    populacao numeric not null,
    pib_per_capita numeric not null,
    crescimento_pct numeric not null,
    nota_populacao numeric not null,
    nota_pib_per_capita numeric not null,
    nota_crescimento numeric not null,
    peso_populacao numeric not null,
    peso_pib_per_capita numeric not null,
    peso_crescimento numeric not null,
    nota_final numeric not null,
    ano_populacao int not null,
    ano_pib int not null,
    ano_populacao_pib int not null,
    ano_inicial int not null,
    versao_formula text not null,
    calculado_em timestamptz not null
);

create table if not exists gold.contexto_macro (
    mes date not null,
    indicador text not null,
    valor numeric,
    unidade text not null,
    regra_agregacao text not null,
    mes_parcial boolean not null,
    variacao_12m numeric,
    sinal text,
    recomendacao text,
    origem text not null,
    atualizado_em timestamptz not null,
    primary key (mes, indicador)
);

create or replace function gold.atualizar()
returns void
language plpgsql
as $$
declare
    hoje date := (now() at time zone 'America/Sao_Paulo')::date;
    v_ano_populacao int;
    v_ano_inicial int;
    v_ano_pib int;
    v_ano_populacao_pib int;
begin
    truncate gold.indicadores_municipio, gold.ranking_expansao, gold.contexto_macro;

    select max(extract(year from data)) into v_ano_populacao -- G1
    from silver.fato_indicador_municipal
    where indicador = 'populacao' and valor is not null;

    select max(extract(year from data)) into v_ano_inicial -- G1
    from silver.fato_indicador_municipal
    where indicador = 'populacao' and valor is not null
      and extract(year from data) <= v_ano_populacao - 2;

    select max(extract(year from data)) into v_ano_pib -- G2
    from silver.fato_indicador_municipal
    where indicador = 'pib' and valor is not null;

    select extract(year from data) into v_ano_populacao_pib -- G2
    from silver.fato_indicador_municipal
    where indicador = 'populacao' and valor is not null
    order by abs(extract(year from data) - v_ano_pib), data desc -- G2
    limit 1;

    insert into gold.indicadores_municipio
    with base as (
        select m.municipio_id, m.nome as municipio, e.estado_id, e.sigla as estado_sigla,
               e.nome as estado, rg.nome as regiao,
               atual.valor as populacao,
               pib.valor as pib_mil_reais,
               do_pib.valor as populacao_do_pib,
               inicial.valor as populacao_inicial
        from silver.dim_municipio m
        join silver.dim_estado e using (estado_id)
        join silver.dim_regiao rg using (regiao_id)
        left join silver.fato_indicador_municipal atual
               on atual.municipio_id = m.municipio_id and atual.indicador = 'populacao'
              and atual.data = make_date(v_ano_populacao, 1, 1) -- G1
        left join silver.fato_indicador_municipal inicial
               on inicial.municipio_id = m.municipio_id and inicial.indicador = 'populacao'
              and inicial.data = make_date(v_ano_inicial, 1, 1) -- G1
        left join silver.fato_indicador_municipal pib
               on pib.municipio_id = m.municipio_id and pib.indicador = 'pib'
              and pib.data = make_date(v_ano_pib, 1, 1) -- G2
        left join silver.fato_indicador_municipal do_pib
               on do_pib.municipio_id = m.municipio_id and do_pib.indicador = 'populacao'
              and do_pib.data = make_date(v_ano_populacao_pib, 1, 1) -- G2
    ),
    por_estado as (
        select estado_id,
               sum(pib_mil_reais) * 1000 / nullif(sum(populacao_do_pib), 0) as pib_per_capita_uf -- G4
        from base
        where pib_mil_reais is not null and populacao_do_pib is not null -- G4
        group by estado_id
    ),
    calculado as (
        select base.*, por_estado.pib_per_capita_uf,
               pib_mil_reais * 1000 / nullif(populacao_do_pib, 0) as pib_per_capita, -- G3
               (populacao / nullif(populacao_inicial, 0) - 1) * 100 as crescimento_pct -- G5
        from base
        left join por_estado using (estado_id)
    ),
    classificado as (
        select *,
               case -- G6
                   when populacao is null then 'sem população no último ano'
                   when populacao not between 50000 and 500000
                       then 'população fora da faixa de 50 mil a 500 mil'
                   when crescimento_pct is null then 'sem população no ano inicial'
                   when pib_per_capita is null then 'sem PIB per capita'
               end as motivo_exclusao
        from calculado
    )
    select municipio_id, municipio, estado_sigla, estado, regiao,
           populacao, v_ano_populacao, pib_mil_reais, v_ano_pib,
           pib_per_capita, v_ano_populacao_pib, pib_per_capita_uf,
           pib_per_capita > pib_per_capita_uf,
           populacao_inicial, v_ano_inicial, crescimento_pct,
           motivo_exclusao is null, motivo_exclusao, now() -- G6
    from classificado;

    insert into gold.ranking_expansao
    with notas as (
        select *,
               round((percent_rank() over (order by populacao) * 100)::numeric, 6)
                   as nota_populacao, -- G7
               round((percent_rank() over (order by pib_per_capita) * 100)::numeric, 6)
                   as nota_pib_per_capita, -- G7
               round((percent_rank() over (order by crescimento_pct) * 100)::numeric, 6)
                   as nota_crescimento -- G7
        from gold.indicadores_municipio
        where elegivel -- G6
    ),
    finais as (
        select *,
               0.40 * nota_crescimento + 0.30 * nota_pib_per_capita
                   + 0.30 * nota_populacao as nota_final -- G8
        from notas
    )
    select row_number() over (order by nota_final desc, populacao desc, municipio_id), -- G9
           municipio_id, municipio, estado_sigla, regiao,
           populacao, pib_per_capita, crescimento_pct,
           nota_populacao, nota_pib_per_capita, nota_crescimento,
           0.30, 0.30, 0.40, nota_final, -- G8
           ano_populacao, ano_pib, ano_populacao_pib, ano_inicial,
           'v1', now() -- G8
    from finais;

    insert into gold.contexto_macro
    with mensal as (
        select date_trunc('month', data)::date as mes, indicador, unidade,
               case indicador
                   when 'selic_meta'
                       then (array_agg(valor order by data desc)
                             filter (where valor is not null))[1] -- G10
                   when 'cambio_usd' then avg(valor) -- G10
                   else max(valor) -- G10
               end as valor
        from silver.fato_indicador_macro
        where data <= hoje -- G10
        group by 1, 2, 3
    ),
    comparado as (
        select atual.*,
               atual.mes = date_trunc('month', hoje)::date as mes_parcial, -- G10
               case
                   when atual.indicador = 'cambio_usd'
                       then (atual.valor / nullif(antes.valor, 0) - 1) * 100 -- G11
                   else atual.valor - antes.valor -- G11
               end as variacao_12m
        from mensal atual
        left join mensal antes
               on antes.indicador = atual.indicador
              and antes.mes = (atual.mes - interval '12 months')::date -- G11
    ),
    sinalizado as (
        select *,
               case
                   when indicador = 'ipca_mensal' or variacao_12m is null then null -- G11
                   when variacao_12m < 0 then 'favoravel' -- G11
                   when variacao_12m > 0 then 'desfavoravel' -- G11
                   else 'estavel' -- G11
               end as sinal
        from comparado
    ),
    recomendado as (
        select mes,
               case when count(*) filter (where sinal = 'favoravel') >= 2 -- G12
                    then 'expandir agora' else 'esperar' end as recomendacao
        from sinalizado
        where not mes_parcial -- G12
        group by mes
        having count(sinal) = 3 -- G12
    )
    select mes, indicador, valor, unidade,
           case indicador
               when 'selic_meta' then 'último valor do mês'
               when 'cambio_usd' then 'média dos dias úteis'
               else 'valor do mês'
           end,
           mes_parcial, variacao_12m, sinal, recomendacao,
           case indicador
               when 'selic_meta' then 'Banco Central (SGS 432)'
               when 'cambio_usd' then 'Banco Central (SGS 10813)'
               else 'IBGE (agregado 7060)'
           end,
           now()
    from sinalizado
    left join recomendado using (mes);
end;
$$;

create or replace function gold.validar()
returns void
language plpgsql
as $$
declare
    falhas text[] := '{}';
begin
    if not exists (select 1 from gold.indicadores_municipio)
       or (select count(*) from gold.indicadores_municipio)
          <> (select count(*) from silver.dim_municipio) then
        falhas := falhas || 'indicadores_municipio não tem uma linha por município'::text;
    end if;

    if not exists (select 1 from gold.ranking_expansao)
       or (select count(*) from gold.ranking_expansao)
          <> (select count(*) from gold.indicadores_municipio where elegivel) then
        falhas := falhas || 'ranking vazio ou diferente dos elegíveis'::text;
    end if;

    if exists (select 1 from gold.ranking_expansao
               where populacao not between 50000 and 500000) then
        falhas := falhas || 'município fora da faixa no ranking'::text;
    end if;

    if exists (select 1 from gold.ranking_expansao
               where abs(nota_final - (peso_crescimento * nota_crescimento
                                       + peso_pib_per_capita * nota_pib_per_capita
                                       + peso_populacao * nota_populacao)) > 0.000001) then
        falhas := falhas || 'nota_final não bate com as notas e pesos'::text;
    end if;

    if exists (select 1 from gold.ranking_expansao group by posicao having count(*) > 1) then
        falhas := falhas || 'posição repetida'::text;
    end if;

    if exists (select 1 from gold.ranking_expansao
               where least(nota_populacao, nota_pib_per_capita, nota_crescimento, nota_final) < 0
                  or greatest(nota_populacao, nota_pib_per_capita, nota_crescimento, nota_final)
                     > 100) then
        falhas := falhas || 'nota fora de 0 a 100'::text;
    end if;

    if (select count(distinct indicador) from gold.contexto_macro
        where indicador in ('selic_meta', 'cambio_usd', 'ipca_mensal', 'ipca_12m')) <> 4 then
        falhas := falhas || 'contexto_macro sem os quatro indicadores'::text;
    end if;

    if exists (select 1 from gold.contexto_macro
               group by date_trunc('month', mes), indicador having count(*) > 1) then
        falhas := falhas || 'contexto_macro com mais de um valor por mês'::text;
    end if;

    if cardinality(falhas) > 0 then
        raise exception 'gold.validar falhou: %', array_to_string(falhas, '; ');
    end if;
end;
$$;
