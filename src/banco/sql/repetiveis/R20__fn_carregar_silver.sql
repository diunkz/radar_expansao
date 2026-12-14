-- Carga da silver a partir da bronze (spec §5.3, regras S1 a S10). Uso: select * from silver.fn_carregar_silver();
--
-- Pode rodar quantas vezes for preciso: só grava linha nova ou que mudou, e roda numa transação só.
-- "xmax = 0" no returning separa a linha inserida da atualizada.
create or replace function silver.fn_carregar_silver()
returns table (etapa text, linhas_inseridas bigint, linhas_atualizadas bigint, rejeitados bigint)
language plpgsql
set search_path = ''
set enable_memoize = off   -- esse cache do Postgres guardaria o JSON inteiro de cada resposta
as $$
declare
  -- O banco usa UTC: depois das 21h, current_date já seria amanhã no Brasil (regra S8).
  v_hoje       constant date := (now() at time zone 'America/Sao_Paulo')::date;
  v_regioes    jsonb;
  v_estados    jsonb;
  v_municipios jsonb;
  v_metropoles jsonb;
begin
  -- Duas cargas ao mesmo tempo (n8n e Python) esperam a vez, em vez de brigar pelas mesmas linhas.
  perform pg_advisory_xact_lock(hashtext('silver.fn_carregar_silver'));

  -- S1: dimensões vêm da resposta de localidades mais recente.
  select b.payload into v_regioes from bronze.api_respostas b
   where b.fonte = 'IBGE' and b.parametros->>'recurso' = 'regioes' order by b.ingerido_em desc, b.id desc limit 1;
  select b.payload into v_estados from bronze.api_respostas b
   where b.fonte = 'IBGE' and b.parametros->>'recurso' = 'estados' order by b.ingerido_em desc, b.id desc limit 1;
  select b.payload into v_municipios from bronze.api_respostas b
   where b.fonte = 'IBGE' and b.parametros->>'recurso' = 'municipios'
     and b.parametros->>'view' = 'nivelado'   -- no outro formato, os códigos viriam nulos
   order by b.ingerido_em desc, b.id desc limit 1;
  select b.payload into v_metropoles from bronze.api_respostas b
   where b.fonte = 'IBGE' and b.parametros->>'recurso' = 'regioes-metropolitanas'
   order by b.ingerido_em desc, b.id desc limit 1;
  if v_regioes is null or v_estados is null or v_municipios is null or v_metropoles is null then
    raise exception 'A bronze não tem as localidades do IBGE. Rode a carga completa antes da silver.';
  end if;

  etapa := 'dim_regiao';
  with gravadas as (
    insert into silver.dim_regiao as d (regiao_id, regiao_sigla, regiao_nome)
    select (x->>'id')::smallint, x->>'sigla', x->>'nome'
    from jsonb_array_elements(v_regioes) x
    on conflict (regiao_id) do update
      set regiao_sigla = excluded.regiao_sigla, regiao_nome = excluded.regiao_nome
      where (d.regiao_sigla, d.regiao_nome) is distinct from (excluded.regiao_sigla, excluded.regiao_nome)
    returning (xmax = 0) as nova
  )
  select count(*) filter (where nova), count(*) filter (where not nova), 0
    into linhas_inseridas, linhas_atualizadas, rejeitados from gravadas;
  return next;

  etapa := 'dim_uf';
  with gravadas as (
    insert into silver.dim_uf as d (uf_id, uf_sigla, uf_nome, regiao_id)
    select (x->>'id')::smallint, x->>'sigla', x->>'nome', (x->'regiao'->>'id')::smallint
    from jsonb_array_elements(v_estados) x
    on conflict (uf_id) do update
      set uf_sigla = excluded.uf_sigla, uf_nome = excluded.uf_nome, regiao_id = excluded.regiao_id
      where (d.uf_sigla, d.uf_nome, d.regiao_id)
            is distinct from (excluded.uf_sigla, excluded.uf_nome, excluded.regiao_id)
    returning (xmax = 0) as nova
  )
  select count(*) filter (where nova), count(*) filter (where not nova), 0
    into linhas_inseridas, linhas_atualizadas, rejeitados from gravadas;
  return next;

  etapa := 'dim_municipio';
  with metropoles as (
    -- O IBGE repete o município quando a região tem sub-regiões: São Paulo vem 5 vezes na dela.
    select (m->>'id')::int as municipio_id, array_agg(distinct x->>'nome' order by x->>'nome') as nomes
    from jsonb_array_elements(v_metropoles) x
    cross join lateral jsonb_array_elements(x->'municipios') m
    group by (m->>'id')::int
  ),
  gravadas as (
    insert into silver.dim_municipio as d
      (municipio_id, municipio_nome, uf_id, regiao_imediata_id, regiao_imediata_nome,
       regiao_intermediaria_nome, eh_capital, regioes_metropolitanas)
    select (x->>'municipio-id')::int, x->>'municipio-nome', (x->>'UF-id')::smallint,
           (x->>'regiao-imediata-id')::int, x->>'regiao-imediata-nome', x->>'regiao-intermediaria-nome',
           exists (select 1 from silver.vw_capitais c where c.municipio_id = (x->>'municipio-id')::int),
           coalesce(p.nomes, '{}')
    from jsonb_array_elements(v_municipios) x
    left join metropoles p on p.municipio_id = (x->>'municipio-id')::int
    on conflict (municipio_id) do update
      set municipio_nome = excluded.municipio_nome, uf_id = excluded.uf_id,
          regiao_imediata_id = excluded.regiao_imediata_id,
          regiao_imediata_nome = excluded.regiao_imediata_nome,
          regiao_intermediaria_nome = excluded.regiao_intermediaria_nome, eh_capital = excluded.eh_capital,
          regioes_metropolitanas = excluded.regioes_metropolitanas
      where (d.municipio_nome, d.uf_id, d.regiao_imediata_id, d.regiao_imediata_nome,
             d.regiao_intermediaria_nome, d.eh_capital, d.regioes_metropolitanas)
            is distinct from (excluded.municipio_nome, excluded.uf_id, excluded.regiao_imediata_id,
                              excluded.regiao_imediata_nome, excluded.regiao_intermediaria_nome,
                              excluded.eh_capital, excluded.regioes_metropolitanas)
    returning (xmax = 0) as nova
  )
  select count(*) filter (where nova), count(*) filter (where not nova), 0
    into linhas_inseridas, linhas_atualizadas, rejeitados from gravadas;
  return next;

  etapa := 'fato_indicador_municipal';
  with aberto as materialized (
    -- Abre o JSON uma vez só. Cruzando direto com dim_indicador, ele seria reaberto para cada indicador.
    select bronze_id, ingerido_em, agregado, variavel, categorias, localidade_id, periodo, valor
    from silver.vw_ibge_agregados_achatado
    where nivel = 'N6'
  ),
  achatado as (
    -- S5: cada linha do IBGE vira um indicador. Na 9514, só as 9 faixas de 60 anos ou mais (sem o Total).
    select a.bronze_id, a.ingerido_em, i.indicador_id, a.agregado,
           a.localidade_id::int as municipio_id, a.periodo::smallint as ano, a.valor
    from aberto a
    join silver.dim_indicador i
      on i.fonte = 'IBGE' and i.granularidade = 'municipio'
     and i.codigo_origem = a.agregado::text and i.variavel = a.variavel::text
    where a.agregado <> 9514
       or a.categorias->>'287' in
          ('93095', '93096', '93097', '93098', '49108', '49109', '60040', '60041', '6653')
  ),
  por_resposta as (
    -- S6: soma das faixas. Se faltar alguma, o total é NULL: melhor sem dado do que com dado a menos.
    -- Fora da 9514 só pode vir um valor; mais de um é categoria misturada, e também vira NULL.
    select bronze_id, ingerido_em, indicador_id, municipio_id, ano,
           case when agregado <> 9514 and count(*) = 1 then min(valor)
                when agregado = 9514 and count(valor) = 9 then sum(valor) end as valor
    from achatado
    group by bronze_id, ingerido_em, indicador_id, agregado, municipio_id, ano
  ),
  mais_recente as (
    -- S7: a mesma chave em mais de uma resposta fica com a mais recente.
    select distinct on (municipio_id, indicador_id, ano) municipio_id, indicador_id, ano, valor, bronze_id
    from por_resposta
    order by municipio_id, indicador_id, ano, ingerido_em desc, bronze_id desc
  ),
  conferida as (
    -- S9: município fora da dimensão não entra, mas é contado.
    select m.*, exists (select 1 from silver.dim_municipio d where d.municipio_id = m.municipio_id) as existe
    from mais_recente m
  ),
  gravadas as (
    insert into silver.fato_indicador_municipal as f (municipio_id, indicador_id, ano, valor, bronze_id)
    select municipio_id, indicador_id, ano, valor, bronze_id from conferida where existe
    on conflict (municipio_id, indicador_id, ano) do update
      set valor = excluded.valor, bronze_id = excluded.bronze_id, atualizado_em = now()
      where (f.valor, f.bronze_id) is distinct from (excluded.valor, excluded.bronze_id)
    returning (xmax = 0) as nova
  )
  select count(*) filter (where nova), count(*) filter (where not nova),
         (select count(*) from conferida where not existe)
    into linhas_inseridas, linhas_atualizadas, rejeitados from gravadas;
  return next;

  etapa := 'fato_indicador_macro';
  with aberto as materialized (
    select bronze_id, ingerido_em, agregado, variavel, categorias, periodo, valor
    from silver.vw_ibge_agregados_achatado
    where nivel = 'N1'
  ),
  achatado as (
    -- IPCA geral e farma: mês AAAAMM vira o dia 1º (S4).
    select a.bronze_id, a.ingerido_em, i.indicador_id, to_date(a.periodo, 'YYYYMM') as data, a.valor
    from aberto a
    join silver.dim_indicador i
      on i.fonte = 'IBGE' and i.granularidade = 'brasil'
     and i.codigo_origem = a.agregado::text and i.variavel = a.variavel::text
     and a.categorias @> i.categorias
    union all
    -- S8: a Selic vem com datas futuras, que ficam de fora.
    select a.bronze_id, a.ingerido_em, i.indicador_id, a.data, a.valor
    from silver.vw_bcb_achatado a
    join silver.dim_indicador i on i.fonte = 'BCB' and i.codigo_origem = a.serie::text
    where a.data <= v_hoje
  ),
  mais_recente as (
    select distinct on (data, indicador_id) data, indicador_id, valor, bronze_id
    from achatado
    order by data, indicador_id, ingerido_em desc, bronze_id desc
  ),
  conferida as (
    -- Data fora do calendário (S2) também é rejeitada e contada.
    select m.*, exists (select 1 from silver.dim_calendario c where c.data = m.data) as existe
    from mais_recente m
  ),
  gravadas as (
    insert into silver.fato_indicador_macro as f (data, indicador_id, valor, bronze_id)
    select data, indicador_id, valor, bronze_id from conferida where existe
    on conflict (data, indicador_id) do update
      set valor = excluded.valor, bronze_id = excluded.bronze_id, atualizado_em = now()
      where (f.valor, f.bronze_id) is distinct from (excluded.valor, excluded.bronze_id)
    returning (xmax = 0) as nova
  )
  select count(*) filter (where nova), count(*) filter (where not nova),
         (select count(*) from conferida where not existe)
    into linhas_inseridas, linhas_atualizadas, rejeitados from gravadas;
  return next;
end;
$$;

revoke execute on function silver.fn_carregar_silver() from public;
