-- PRD v1.5 §5.6: quantas lojas abrir agora, conforme a leitura do semáforo.
alter table gold.momento_expansao
  add column if not exists lojas_recomendadas_agora smallint;
comment on column gold.momento_expansao.lojas_recomendadas_agora is
  'Máximo de lojas para abrir agora (prd.md §5.6). Em Cautela é 1, e pode ser nenhuma. Quais: posicao_recomendada <= este número';
