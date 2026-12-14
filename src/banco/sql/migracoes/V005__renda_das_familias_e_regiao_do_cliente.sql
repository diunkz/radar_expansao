-- PRD v1.3: renda das famílias no lugar do PIB per capita, aviso de PIB atípico e região do cliente fora.

-- Um município pode estar em mais de uma região (39 estão: ex.: Entorno do DF), por isso é uma lista.
alter table silver.dim_municipio
  add column if not exists regioes_metropolitanas text[] not null default '{}';

alter table gold.indicadores_municipio
  add column if not exists ano_renda                     smallint,   -- ano do Censo da renda (hoje 2022)
  add column if not exists renda_mensal_por_pessoa_reais numeric,    -- renda do domicílio ÷ moradores, média
  add column if not exists pib_pc_vs_mediana_uf          numeric,    -- razão: 3,0 = 3 vezes a mediana do estado
  add column if not exists pib_atipico                   boolean;    -- acima do limite de aviso_pib_atipico

alter table gold.ranking_expansao
  add column if not exists renda_mensal_por_pessoa_reais numeric,
  add column if not exists pib_atipico                   boolean;    -- só aviso: não muda a nota
comment on column gold.ranking_expansao.motivo_inelegibilidade is
  'capital | regiao_atual_do_cliente | fora_da_faixa | dados_insuficientes';

alter table gold.metodologia_ranking
  add column if not exists valor_texto text;                         -- filtro_regiao_cliente: nome da região no IBGE
alter table gold.metodologia_ranking drop constraint if exists metodologia_ranking_item_tipo_check;
alter table gold.metodologia_ranking add constraint metodologia_ranking_item_tipo_check
  check (item_tipo in ('criterio', 'filtro', 'ajuste', 'aviso'));
