-- Metodologia do ranking v1.5 (prd.md §5, spec §6.3): pesos, filtros, penalidade, aviso, recomendação e ritmo.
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
    ('renda', 'criterio', 'Renda mensal por pessoa das famílias, em média (Censo 2022)',
     'IBGE 10295 var 13431', null, null, null, 'PN-06',
     'Sustenta o ticket médio e o mix de higiene e beleza. O PIB por habitante não serve aqui: petróleo e mineração o inflam sem passar pelo bolso do morador. Dado de 2022; a média esconde desigualdade.'),
    ('densidade', 'criterio', 'Habitantes por km² (população atual sobre a área do Censo 2022)',
     'IBGE 6579 var 9324 + IBGE 4714 var 6318', null, null, null, 'PN-05',
     'Mais gente morando perto da loja significa mais cupons por dia.'),
    ('escala', 'criterio', 'População estimada mais recente',
     'IBGE 6579 var 9324', null, null, null, 'PN-03',
     'Tamanho do mercado, dentro da faixa de cidades médias.'),
    ('filtro_populacao', 'filtro', 'Cidade média: população dentro da faixa',
     'IBGE 6579 var 9324', 50000, 500000, null, 'PN-03',
     'Sustenta uma loja de rede sem a saturação das metrópoles. Abaixo do mínimo, uma usina ou mina sozinha distorce o crescimento do PIB.'),
    ('filtro_capital', 'filtro', 'Capitais ficam fora',
     'IBGE localidades', null, null, null, 'PN-03',
     'O cliente quer sair da capital, onde o mercado é saturado e loja nova só cresce tirando cliente da concorrente.'),
    ('filtro_regiao_cliente', 'filtro', 'Ficam fora as cidades da região onde o cliente já tem lojas',
     'IBGE localidades (regiões metropolitanas)', null, null, null, 'PN-03',
     'O plano é crescer fora da região atual. Uma loja perto das que já existem poderia dividir o mesmo cliente.'),
    ('filtro_dados', 'filtro', 'Os 5 critérios precisam ter dado',
     'IBGE', null, null, null, 'PN-11',
     'Sem dado, sem nota. Falta de dado só para o alerta de diluição não tira a cidade do ranking.'),
    ('penalidade_diluicao', 'ajuste', 'Desconto na nota quando a população cresce mais rápido que a economia',
     'IBGE 5938 var 37 + IBGE 7060 var 63 + crescimento da população', null, null, 0.10, 'PN-02',
     'A economia por habitante está encolhendo. Sem o desconto, o critério de maior peso premiaria essa cidade.'),
    ('aviso_pib_atipico', 'aviso', 'Aviso quando o PIB por habitante é muito maior que o da cidade típica do estado (limite em número de vezes)',
     'IBGE 5938 var 37 + população do mesmo ano', null, 3, null, 'PN-02',
     'Um PIB tão acima do normal pode vir de poucas atividades grandes, como petróleo, mineração ou porto. O alerta de diluição fica pouco confiável. Não muda a nota.'),
    ('recomendacao_lojas', 'recomendacao', 'Quantas cidades entram na recomendação: uma por loja do plano de 2027',
     'Plano do cliente', null, 5, null, 'PN-12',
     'O cliente vai abrir 5 lojas. O ranking completo continua na tela.'),
    ('recomendacao_por_regiao', 'recomendacao', 'Máximo de cidades da mesma região imediata na recomendação',
     'IBGE localidades (regiões imediatas)', null, 1, null, 'PN-03',
     'Região imediata reúne cidades em que as pessoas se deslocam para compras, trabalho e saúde. Duas lojas ali poderiam dividir o mesmo cliente. Não muda a nota nem a posição.'),
    ('ritmo_neutro', 'recomendacao', 'Total de lojas do plano, contando as já abertas, quando o semáforo está Neutro, ou Favorável ainda sem o 2º mês seguido',
     'Decisão do squad sobre a leitura do semáforo', null, 2, null, 'PN-08',
     'Abrir as primeiras da lista e reavaliar no 2º semestre limita o risco sem parar o plano. Todas as lojas do plano só são liberadas com 2 meses seguidos de leitura Favorável.'),
    ('ritmo_cautela', 'recomendacao', 'Máximo de lojas do plano, contando as já abertas, quando o semáforo está em Cautela (pode ser nenhuma)',
     'Decisão do squad sobre a leitura do semáforo', 0, 1, null, 'PN-08',
     'Com o cenário contra, segurar o caixa é uma recomendação válida. A lista fica como prioridade para quando o cenário melhorar.')
),
perfis (perfil, nota_do_perfil) as (
  values
    ('proximidade',  ''),
    ('pesos_iguais', 'Perfil de teste: todos os critérios pesam igual, para ver se o ranking é estável. '),
    ('premium',      'Perfil de comparação: rede premium, em que a renda pesa mais. ')
)
insert into gold.metodologia_ranking
  (perfil, item_id, item_tipo, descricao, indicador_fonte, peso, valor_min, valor_max, valor_texto, fator,
   principio, justificativa, versao)
select
  perfis.perfil, itens.item_id, itens.item_tipo, itens.descricao, itens.indicador_fonte, pesos.peso,
  itens.valor_min, itens.valor_max,
  case itens.item_id when 'filtro_regiao_cliente' then 'Região Metropolitana de São Paulo' end,
  itens.fator, itens.principio,
  case when itens.item_tipo = 'criterio' then perfis.nota_do_perfil else '' end || itens.justificativa,
  'v1.5'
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
  valor_texto     = excluded.valor_texto,
  fator           = excluded.fator,
  principio       = excluded.principio,
  justificativa   = excluded.justificativa,
  versao          = excluded.versao;
