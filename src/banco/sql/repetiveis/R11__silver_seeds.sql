-- Cargas fixas da silver (spec §4.2): indicadores, calendário e capitais.

insert into silver.dim_indicador
  (indicador_id, nome, unidade, fonte, codigo_origem, variavel, categorias, periodicidade, granularidade)
values
  ('populacao_estimada',      'População estimada',                      'pessoas',     'IBGE', '6579',  '9324', '{}',             'anual',  'municipio'),
  ('pib_mil_reais',           'PIB a preços correntes',                  'mil_reais',   'IBGE', '5938',  '37',   '{}',             'anual',  'municipio'),
  ('populacao_censo',         'População no Censo',                      'pessoas',     'IBGE', '4714',  '93',   '{}',             'censo',  'municipio'),
  ('area_km2',                'Área territorial',                        'km2',         'IBGE', '4714',  '6318', '{}',             'censo',  'municipio'),
  ('populacao_60_mais_censo', 'População com 60 anos ou mais no Censo',  'pessoas',     'IBGE', '9514',  '93',   '{"287": "60+ (soma de 9 categorias)"}', 'censo', 'municipio'),
  ('renda_mensal_por_pessoa_censo', 'Renda mensal por pessoa do domicílio no Censo, média', 'reais', 'IBGE', '10295', '13431', '{}', 'censo', 'municipio'),
  ('ipca_mensal',             'IPCA geral, variação no mês',             'pct',         'IBGE', '7060',  '63',   '{"315": "7169"}', 'mensal', 'brasil'),
  ('ipca_12m',                'IPCA geral, acumulado em 12 meses',       'pct',         'IBGE', '7060',  '2265', '{"315": "7169"}', 'mensal', 'brasil'),
  ('ipca_farma_mensal',       'IPCA de produtos farmacêuticos, variação no mês',       'pct', 'IBGE', '7060', '63',   '{"315": "7662"}', 'mensal', 'brasil'),
  ('ipca_farma_12m',          'IPCA de produtos farmacêuticos, acumulado em 12 meses', 'pct', 'IBGE', '7060', '2265', '{"315": "7662"}', 'mensal', 'brasil'),
  ('selic_meta',              'Meta da taxa Selic',                      'pct_aa',      'BCB',  '432',   null,   '{}',             'diaria', 'brasil'),
  ('cambio_usd_compra',       'Dólar comercial, cotação de compra',      'brl_por_usd', 'BCB',  '10813', null,   '{}',             'diaria', 'brasil')
on conflict (indicador_id) do update set
  nome          = excluded.nome,
  unidade       = excluded.unidade,
  fonte         = excluded.fonte,
  codigo_origem = excluded.codigo_origem,
  variavel      = excluded.variavel,
  categorias    = excluded.categorias,
  periodicidade = excluded.periodicidade,
  granularidade = excluded.granularidade;

-- Regra S2. Para estender, mude a data final: só os dias novos entram.
insert into silver.dim_calendario (data, ano, mes, ano_mes, trimestre, nome_mes, eh_fim_de_semana)
select
  dia::date,
  extract(year from dia),
  extract(month from dia),
  date_trunc('month', dia)::date,
  extract(quarter from dia),
  (array['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'])[extract(month from dia)::int],
  extract(isodow from dia) in (6, 7)
from generate_series(timestamp '2001-01-01', timestamp '2027-12-31', interval '1 day') as dia
on conflict (data) do nothing;

-- As 27 capitais (códigos validados na API de localidades). A carga da silver usa para preencher
-- dim_municipio.eh_capital (regra S1).
create or replace view silver.vw_capitais as
select unnest(array[
  1100205, 1200401, 1302603, 1400100, 1501402, 1600303, 1721000, 2111300, 2211001,
  2304400, 2408102, 2507507, 2611606, 2704302, 2800308, 2927408, 3106200, 3205309,
  3304557, 3550308, 4106902, 4205407, 4314902, 5002704, 5103403, 5208707, 5300108
]) as municipio_id;
