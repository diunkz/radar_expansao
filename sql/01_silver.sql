create table if not exists silver.dim_regiao (
    regiao_id int primary key,
    sigla text not null,
    nome text not null
);

create table if not exists silver.dim_estado (
    estado_id int primary key,
    sigla text not null,
    nome text not null,
    regiao_id int not null references silver.dim_regiao
);

create table if not exists silver.dim_municipio (
    municipio_id int primary key,
    nome text not null,
    estado_id int not null references silver.dim_estado
);

create table if not exists silver.dim_calendario (
    data date primary key,
    ano int not null,
    trimestre int not null,
    mes int not null
);

create table if not exists silver.fato_indicador_municipal (
    municipio_id int not null references silver.dim_municipio,
    indicador text not null,
    data date not null references silver.dim_calendario,
    valor numeric,
    unidade text not null,
    bronze_id bigint not null references bronze.api_responses,
    primary key (municipio_id, indicador, data)
);

create table if not exists silver.fato_indicador_macro (
    indicador text not null,
    data date not null references silver.dim_calendario,
    valor numeric,
    unidade text not null,
    bronze_id bigint not null references bronze.api_responses,
    primary key (indicador, data)
);

-- Texto do IBGE ou do BCB para número; o que não for número vira nulo, nunca zero.
create or replace function silver.converter_numero(texto text)
returns numeric
language sql
immutable
as $$
    select case when texto ~ '^-?[0-9]+(\.[0-9]+)?$' then texto::numeric end -- S3, S4
$$;

create or replace function silver.atualizar()
returns void
language plpgsql
as $$
declare
    hoje date := (now() at time zone 'America/Sao_Paulo')::date;
begin
    -- A função roda em uma única transação: se algo falhar, a silver anterior continua.
    truncate silver.fato_indicador_municipal, silver.fato_indicador_macro, -- S8
             silver.dim_calendario, silver.dim_municipio, silver.dim_estado, silver.dim_regiao;

    insert into silver.dim_regiao (regiao_id, sigla, nome)
    select distinct on (regiao_id) -- S6
           (item ->> 'id')::int as regiao_id, item ->> 'sigla', item ->> 'nome' -- S5
    from bronze.api_responses r
    cross join lateral jsonb_array_elements(r.payload) as item
    where r.status = 'sucesso' -- S1
      and r.source = 'ibge' and r.endpoint like '%/localidades/regioes'
    order by regiao_id, r.ingested_at desc, r.id desc; -- S6

    insert into silver.dim_estado (estado_id, sigla, nome, regiao_id)
    select distinct on (estado_id) -- S6
           (item ->> 'id')::int as estado_id, item ->> 'sigla', item ->> 'nome', -- S5
           (item -> 'regiao' ->> 'id')::int -- S5
    from bronze.api_responses r
    cross join lateral jsonb_array_elements(r.payload) as item
    where r.status = 'sucesso' -- S1
      and r.source = 'ibge' and r.endpoint like '%/localidades/estados'
    order by estado_id, r.ingested_at desc, r.id desc; -- S6

    insert into silver.dim_municipio (municipio_id, nome, estado_id)
    select distinct on (municipio_id) -- S6
           (item ->> 'id')::int as municipio_id, item ->> 'nome', -- S5
           (item #>> '{regiao-imediata,regiao-intermediaria,UF,id}')::int -- S5
    from bronze.api_responses r
    cross join lateral jsonb_array_elements(r.payload) as item
    where r.status = 'sucesso' -- S1
      and r.source = 'ibge' and r.endpoint like '%/localidades/municipios'
    order by municipio_id, r.ingested_at desc, r.id desc; -- S6

    drop table if exists pg_temp.municipal, pg_temp.macro;

    create temp table municipal on commit drop as
    select distinct on (municipio_id, indicador, data) -- S6
           (serie -> 'localidade' ->> 'id')::int as municipio_id, -- S2, S5
           case r.parameters ->> 'agregado' when '6579' then 'populacao' else 'pib' end as indicador,
           make_date(ponto.key::int, 1, 1) as data, -- S4
           silver.converter_numero(ponto.value) as valor, -- S3, S4
           case r.parameters ->> 'agregado' when '6579' then 'pessoas' else 'mil_reais' end as unidade,
           r.id as bronze_id
    from bronze.api_responses r
    cross join lateral jsonb_array_elements(r.payload) as variavel -- S2
    cross join lateral jsonb_array_elements(variavel -> 'resultados') as resultado -- S2
    cross join lateral jsonb_array_elements(resultado -> 'series') as serie -- S2
    cross join lateral jsonb_each_text(serie -> 'serie') as ponto -- S2
    where r.status = 'sucesso' -- S1
      and r.source = 'ibge'
      and r.parameters ->> 'agregado' in ('6579', '5938')
      and r.parameters ? 'variavel'
      and make_date(ponto.key::int, 1, 1) <= hoje -- S7
    order by municipio_id, indicador, data, r.ingested_at desc, r.id desc; -- S6

    create temp table macro on commit drop as
    select distinct on (indicador, data) -- S6
           indicador, data, valor, unidade, bronze_id
    from (
        select case variavel ->> 'id' when '63' then 'ipca_mensal' else 'ipca_12m' end as indicador,
               to_date(ponto.key, 'YYYYMM') as data, -- S4
               silver.converter_numero(ponto.value) as valor, -- S3, S4
               'percentual' as unidade,
               r.id as bronze_id,
               r.ingested_at
        from bronze.api_responses r
        cross join lateral jsonb_array_elements(r.payload) as variavel -- S2
        cross join lateral jsonb_array_elements(variavel -> 'resultados') as resultado -- S2
        cross join lateral jsonb_array_elements(resultado -> 'series') as serie -- S2
        cross join lateral jsonb_each_text(serie -> 'serie') as ponto -- S2
        where r.status = 'sucesso' -- S1
          and r.source = 'ibge'
          and r.parameters ->> 'agregado' = '7060'
          and r.parameters ? 'variavel'

        union all

        select case r.parameters ->> 'serie' when '432' then 'selic_meta' else 'cambio_usd' end,
               to_date(item ->> 'data', 'DD/MM/YYYY'), -- S4
               silver.converter_numero(item ->> 'valor'), -- S3, S4
               case r.parameters ->> 'serie'
                   when '432' then 'percentual_ao_ano' else 'brl_por_usd'
               end,
               r.id,
               r.ingested_at
        from bronze.api_responses r
        cross join lateral jsonb_array_elements(r.payload) as item
        where r.status = 'sucesso' -- S1
          and r.source = 'bcb'
          and r.parameters ->> 'serie' in ('432', '10813')
    ) as pontos
    where data <= hoje -- S7
    order by indicador, data, ingested_at desc, bronze_id desc; -- S6

    insert into silver.dim_calendario (data, ano, trimestre, mes)
    select dia::date, extract(year from dia), extract(quarter from dia), extract(month from dia)
    from (
        select min(data) as inicio
        from (select data from municipal union all select data from macro) as datas
    ) as limite
    cross join lateral generate_series(limite.inicio, hoje, interval '1 day') as dia; -- S7

    insert into silver.fato_indicador_municipal
    select municipio_id, indicador, data, valor, unidade, bronze_id from municipal;

    insert into silver.fato_indicador_macro
    select indicador, data, valor, unidade, bronze_id from macro;

    drop table pg_temp.municipal, pg_temp.macro;
end;
$$;
