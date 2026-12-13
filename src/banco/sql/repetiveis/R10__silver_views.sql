-- Views da silver: abrem o JSON da bronze em linhas (spec §5.1 e §5.2) e dão a marca d'água (§7).

-- Uma linha por variável, categoria, localidade e período de qualquer agregado do IBGE.
--
-- O "offset 0" do fim não é enfeite: ele faz o Postgres calcular as colunas ANTES de ordenar ou
-- agrupar. Sem ele, um "group by" sobre a view carrega o JSON inteiro em cada linha e estoura o
-- disco temporário do Supabase. O preço: um filtro na consulta de fora não evita abrir tudo (~4 s).
create or replace view silver.vw_ibge_agregados_achatado as
select
  b.id                                  as bronze_id,
  b.ingerido_em,
  (b.parametros->>'agregado')::int      as agregado,
  (v->>'id')::int                       as variavel,
  coalesce((select jsonb_object_agg(c->>'id', k.key)
              from jsonb_array_elements(r->'classificacoes') c
              cross join lateral jsonb_each(c->'categoria') k), '{}'::jsonb) as categorias,
  (s->'localidade'->>'id')              as localidade_id,
  (s->'localidade'->'nivel'->>'id')     as nivel,
  p.key                                 as periodo,
  case
    when p.value ~ '^-?\d+(\.\d+)?$' then p.value::numeric
    when p.value = '-' and (b.parametros->>'agregado')::int = 9514 then 0   -- 9514: '-' = ninguém na faixa de idade
  end                                   as valor   -- '...', '..', 'X' (e '-' fora da 9514) → NULL
from bronze.api_respostas b
cross join lateral jsonb_array_elements(b.payload)     v
cross join lateral jsonb_array_elements(v->'resultados') r
cross join lateral jsonb_array_elements(r->'series')     s
cross join lateral jsonb_each_text(s->'serie')           p
where b.fonte = 'IBGE'
  and b.endpoint like '/api/v3/agregados/%'
offset 0;

-- Uma linha por série e data do Banco Central.
create or replace view silver.vw_bcb_achatado as
select
  b.id                                   as bronze_id,
  b.ingerido_em,
  (b.parametros->>'serie')::int          as serie,
  to_date(e->>'data', 'DD/MM/YYYY')      as data,
  case when e->>'valor' ~ '^-?\d+(\.\d+)?$' then (e->>'valor')::numeric end as valor
from bronze.api_respostas b
cross join lateral jsonb_array_elements(b.payload) e
where b.fonte = 'BCB'
offset 0;

-- Último período salvo de cada indicador: o ponto de partida do incremental.
create or replace view silver.vw_ultimo_periodo as
select indicador_id, max(ano)::text as ultimo_periodo
from silver.fato_indicador_municipal
group by indicador_id
union all
select indicador_id, to_char(max(data), 'YYYY-MM-DD')
from silver.fato_indicador_macro
group by indicador_id;
