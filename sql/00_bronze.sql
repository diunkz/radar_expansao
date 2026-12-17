create schema if not exists bronze;
create schema if not exists silver;
create schema if not exists gold;

create table if not exists bronze.api_responses (
    id bigint generated always as identity primary key,
    source text not null check (source in ('ibge', 'bcb')),
    endpoint text not null,
    parameters jsonb not null,
    payload jsonb,
    payload_hash text generated always as (md5(payload::text)) stored,
    ingested_at timestamptz not null default now(),
    execution_id text not null,
    status text not null check (status in ('sucesso', 'erro')),
    error_message text
);

create index if not exists api_responses_chamada_idx
    on bronze.api_responses (source, endpoint, id desc);

-- Único ponto de gravação. Devolve false quando a resposta é igual à última de sucesso.
create or replace function bronze.registrar(
    p_source text,
    p_endpoint text,
    p_parameters jsonb,
    p_payload jsonb,
    p_execution_id text,
    p_status text,
    p_error_message text default null
) returns boolean
language plpgsql
as $$
declare
    ultimo_hash text;
begin
    if p_status = 'sucesso' then
        select payload_hash into ultimo_hash
        from bronze.api_responses
        where source = p_source
          and endpoint = p_endpoint
          and parameters = p_parameters
          and status = 'sucesso'
        order by ingested_at desc, id desc
        limit 1;

        if ultimo_hash = md5(p_payload::text) then
            return false;
        end if;
    end if;

    insert into bronze.api_responses
        (source, endpoint, parameters, payload, execution_id, status, error_message)
    values
        (p_source, p_endpoint, p_parameters, p_payload, p_execution_id, p_status, p_error_message);
    return true;
end;
$$;

-- Ano (população e PIB), aaaamm (IPCA) ou aaaa-mm-dd (BCB) mais recente já salvo.
create or replace function bronze.ultimos_periodos()
returns table (indicador text, ultimo_periodo text)
language sql
stable
as $$
    select case r.parameters ->> 'agregado'
               when '6579' then 'populacao'
               when '5938' then 'pib'
               when '7060' then 'ipca'
           end,
           max(periodo)
    from bronze.api_responses r
    cross join lateral jsonb_array_elements(r.payload) as variavel
    cross join lateral jsonb_array_elements(variavel -> 'resultados') as resultado
    cross join lateral jsonb_array_elements(resultado -> 'series') as serie
    cross join lateral jsonb_object_keys(serie -> 'serie') as periodo
    where r.source = 'ibge'
      and r.status = 'sucesso'
      and r.parameters ? 'variavel'
    group by 1

    union all

    select case r.parameters ->> 'serie'
               when '432' then 'selic_meta'
               when '10813' then 'cambio_usd'
           end,
           max(to_date(item ->> 'data', 'DD/MM/YYYY'))::text
    from bronze.api_responses r
    cross join lateral jsonb_array_elements(r.payload) as item
    where r.source = 'bcb'
      and r.status = 'sucesso'
    group by 1
$$;
