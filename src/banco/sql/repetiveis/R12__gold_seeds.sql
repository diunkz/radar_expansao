-- Metodologia do ranking v1.2 (prd.md §5, spec §6.3): pesos, filtros e penalidade de diluição.
-- Mudou peso, filtro ou fator? Primeiro prd.md e spec.md, depois aqui, com versao nova.

with pesos (perfil, item_id, peso) as (
  values
    ('proximidade',  'crescimento',    0.30),
    ('proximidade',  'envelhecimento', 0.20),
    ('proximidade',  'renda',          0.20),
    ('proximidade',  'densidade',      0.15),
    ('proximidade',  'escala',         0.15),
    ('pesos_iguais', 'crescimento',    0.20),
    ('pesos_iguais', 'envelhecimento', 0.20),
    ('pesos_iguais', 'renda',          0.20),
    ('pesos_iguais', 'densidade',      0.20),
    ('pesos_iguais', 'escala',         0.20),
    ('premium',      'crescimento',    0.20),
    ('premium',      'envelhecimento', 0.15),
    ('premium',      'renda',          0.40),
    ('premium',      'densidade',      0.10),
    ('premium',      'escala',         0.15)
),
itens (item_id, item_tipo, descricao, indicador_fonte, valor_min, valor_max, fator, principio, justificativa) as (
  values
    ('crescimento', 'criterio', 'Crescimento da população por ano, do Censo 2022 à estimativa mais recente',
     'IBGE 4714 var 93 + IBGE 6579 var 9324', null::numeric, null::numeric, null::numeric, 'PN-03',
     'Cidade que cresce traz demanda nova, sem lealdade a marca; cidade parada vira guerra de preço.'),
    ('envelhecimento', 'criterio', 'Parcela da população com 60 anos ou mais (Censo 2022)',
     'IBGE 9514 var 93 + IBGE 4714 var 93', null, null, null, 'PN-04',
     'Idosos concentram o uso contínuo de medicamentos: compra frequente e fidelidade.'),
    ('renda', 'criterio', 'PIB por habitante no ano de PIB mais recente',
     'IBGE 5938 var 37 + população do mesmo ano', null, null, null, 'PN-06',
     'Sustenta o ticket médio e o mix de higiene e beleza. É aproximação: PIB por habitante não é renda das famílias.'),
    ('densidade', 'criterio', 'Habitantes por km² (população atual sobre a área do Censo 2022)',
     'IBGE 6579 var 9324 + IBGE 4714 var 6318', null, null, null, 'PN-05',
     'Mais gente morando perto da loja significa mais cupons por dia.'),
    ('escala', 'criterio', 'População estimada mais recente',
     'IBGE 6579 var 9324', null, null, null, 'PN-03',
     'Tamanho do mercado, dentro da faixa de cidades médias.'),
    ('filtro_populacao', 'filtro', 'Cidade média: população dentro da faixa',
     'IBGE 6579 var 9324', 50000, 500000, null, 'PN-03',
     'Sustenta uma loja de rede sem a saturação das metrópoles. Abaixo do mínimo, usinas e mineração distorcem o PIB por habitante.'),
    ('filtro_capital', 'filtro', 'Capitais ficam fora',
     'IBGE localidades', null, null, null, 'PN-03',
     'O cliente quer sair da capital, onde o mercado saturado vira disputa de soma zero.'),
    ('filtro_dados', 'filtro', 'Os 5 critérios precisam ter dado',
     'IBGE', null, null, null, 'PN-11',
     'Sem dado, sem nota. Falta de dado só para o alerta de diluição não tira a cidade do ranking.'),
    ('penalidade_diluicao', 'ajuste', 'Desconto na nota quando a população cresce mais rápido que a economia',
     'IBGE 5938 var 37 + IBGE 7060 var 63 + crescimento da população', null, null, 0.10, 'PN-02',
     'A renda por habitante está diluindo. Sem o desconto, o critério de maior peso premiaria essa cidade.')
),
perfis (perfil, nota_do_perfil) as (
  values
    ('proximidade',  ''),
    ('pesos_iguais', 'Perfil de teste: todos os critérios pesam igual, para ver se o ranking é estável. '),
    ('premium',      'Perfil de comparação: rede premium, em que a renda pesa mais. ')
)
insert into gold.metodologia_ranking
  (perfil, item_id, item_tipo, descricao, indicador_fonte, peso, valor_min, valor_max, fator, principio,
   justificativa, versao)
select
  perfis.perfil, itens.item_id, itens.item_tipo, itens.descricao, itens.indicador_fonte, pesos.peso,
  itens.valor_min, itens.valor_max, itens.fator, itens.principio,
  case when itens.item_tipo = 'criterio' then perfis.nota_do_perfil else '' end || itens.justificativa,
  'v1.2'
from perfis
cross join itens
left join pesos on pesos.perfil = perfis.perfil and pesos.item_id = itens.item_id
on conflict (perfil, item_id) do update set
  item_tipo       = excluded.item_tipo,
  descricao       = excluded.descricao,
  indicador_fonte = excluded.indicador_fonte,
  peso            = excluded.peso,
  valor_min       = excluded.valor_min,
  valor_max       = excluded.valor_max,
  fator           = excluded.fator,
  principio       = excluded.principio,
  justificativa   = excluded.justificativa,
  versao          = excluded.versao;
