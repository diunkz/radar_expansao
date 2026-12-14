-- PRD v1.4 §5.7: Top 5 recomendado com no máximo 1 cidade por região imediata do IBGE.

-- O nome não serve de chave: são 510 regiões imediatas e 508 nomes.
alter table silver.dim_municipio
  add column if not exists regiao_imediata_id int;

alter table gold.ranking_expansao
  add column if not exists regiao_imediata_id   int,
  add column if not exists regiao_imediata_nome text,
  add column if not exists posicao_recomendada  int;   -- 1 a 5 no Top 5 recomendado; nula fora dele
comment on column gold.ranking_expansao.posicao_recomendada is
  'Ordem no Top 5 recomendado (prd.md §5.7). Não muda nota_final nem posicao_nacional';

alter table gold.metodologia_ranking drop constraint if exists metodologia_ranking_item_tipo_check;
alter table gold.metodologia_ranking add constraint metodologia_ranking_item_tipo_check
  check (item_tipo in ('criterio', 'filtro', 'ajuste', 'aviso', 'recomendacao'));
