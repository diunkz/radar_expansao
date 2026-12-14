-- PRD v1.6 §5.6: Favorável só libera as lojas do plano no 2º mês seguido.
alter table gold.momento_expansao
  add column if not exists leitura_mes_anterior text
    check (leitura_mes_anterior in ('Favorável','Neutro','Cautela'));
comment on column gold.momento_expansao.leitura_mes_anterior is
  'Leitura do mês logo antes de data_referencia, com os dados de hoje. Vazia se faltar dado naquele mês. Favorável só vale com as duas iguais (prd.md §5.6)';
