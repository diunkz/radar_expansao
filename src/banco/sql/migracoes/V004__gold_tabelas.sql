-- Gold: uma tabela por grupo de perguntas do PRD (spec §4.3 e §8).
create table if not exists gold.indicadores_municipio (          -- P3, P4, P5, P8
  municipio_id            int primary key,
  municipio_nome          text not null,
  uf_sigla                char(2) not null,
  uf_nome                 text not null,
  regiao_nome             text not null,
  eh_capital              boolean not null,
  ano_populacao           smallint,          -- ano da estimativa mais recente (hoje 2026)
  populacao               numeric,
  populacao_censo_2022    numeric,
  cresc_pop_aa_pct        numeric,           -- CAGR Censo 2022 → ano_populacao, em %
  cresc_pop_total_pct     numeric,
  area_km2                numeric,           -- Censo 2022 (4714 var 6318)
  densidade_hab_km2       numeric,           -- populacao / area_km2
  ano_pib                 smallint,          -- ano do PIB mais recente (hoje 2023)
  pib_mil_reais           numeric,
  populacao_ref_pib       numeric,           -- população usada no denominador do PIB per capita
  pib_per_capita_reais    numeric,
  pib_pc_vs_media_uf      numeric,           -- razão: 1,20 = 20% acima da média do estado (P5)
  ano_pib_base            smallint,          -- ano_pib - 4 (hoje 2019)
  pib_mil_reais_base      numeric,
  ipca_acum_periodo_pct   numeric,           -- IPCA acumulado de jan/(ano_pib_base+1) a dez/ano_pib
  cresc_pib_real_aa_pct   numeric,           -- CAGR do PIB deflacionado pelo IPCA
  alerta_diluicao         boolean,           -- cresc_pop_aa_pct > cresc_pib_real_aa_pct (P8)
  pct_pop_60_mais         numeric,           -- % de 60+ no Censo 2022
  faixa_populacional      text,              -- '<50 mil', '50–100 mil', '100–250 mil', '250–500 mil', '>500 mil'
  atualizado_em           timestamptz not null default now()
);

create table if not exists gold.ranking_expansao (               -- P1, P2, P6, P7, P9
  municipio_id            int primary key,
  municipio_nome          text not null,
  uf_sigla                char(2) not null,
  regiao_nome             text not null,
  elegivel                boolean not null,
  motivo_inelegibilidade  text,              -- capital | fora_da_faixa | dados_insuficientes
  nota_crescimento        numeric,           -- 0–100 (percentil entre elegíveis)
  nota_envelhecimento     numeric,
  nota_renda              numeric,
  nota_densidade          numeric,
  nota_escala             numeric,
  nota_base               numeric,           -- 0–100, soma ponderada do perfil 'proximidade' (oficial), ANTES da penalidade
  fator_penalidade        numeric,           -- 0.90 se alerta_diluicao = true; 1.00 caso contrário (inclusive alerta NULL) — D-15
  nota_final              numeric,           -- nota_base * fator_penalidade (é a nota que ordena o ranking)
  posicao_nacional        int,               -- pela nota_final
  posicao_uf              int,
  posicao_pesos_iguais    int,               -- teste de robustez (PRD §5.5), com penalidade
  posicao_sem_penalidade  int,               -- pela nota_base, para mostrar o efeito da penalidade (PRD §5.3)
  -- valores brutos para explicar a nota na tela
  populacao               numeric,
  cresc_pop_aa_pct        numeric,
  pct_pop_60_mais         numeric,
  pib_per_capita_reais    numeric,
  densidade_hab_km2       numeric,
  alerta_diluicao         boolean,
  versao_metodologia      text not null,     -- ex.: 'v1.2'
  calculado_em            timestamptz not null default now()
);

create table if not exists gold.metodologia_ranking (            -- P7, P9 e página "Como calculamos"
  perfil           text not null check (perfil in ('proximidade','pesos_iguais','premium')),
  item_id          text not null,             -- crescimento, envelhecimento, renda, densidade, escala, filtro_populacao, filtro_capital, filtro_dados, penalidade_diluicao
  item_tipo        text not null check (item_tipo in ('criterio','filtro','ajuste')),
  descricao        text not null,
  indicador_fonte  text,                      -- ex.: 'IBGE 6579 var 9324 + IBGE 4714 var 93'
  peso             numeric,                   -- só para critérios; soma = 1 por perfil
  valor_min        numeric,                   -- só para filtros
  valor_max        numeric,
  fator            numeric,                   -- só para ajustes: 0.10 = desconto de 10% na nota (penalidade_diluicao)
  principio        text,                      -- princípio de negócio de origem, ex.: 'PN-02' (docs/negocio/principios_negocio.md)
  justificativa    text not null,
  versao           text not null,
  primary key (perfil, item_id)
);

create table if not exists gold.contexto_macro (                 -- P10, P11, P12
  ano_mes                   date primary key, -- 1º dia do mês, desde 2020-01-01
  selic_meta_fim_mes        numeric,          -- % a.a. no último dia do mês (≤ hoje)
  selic_var_12m_pp          numeric,          -- p.p. vs. mesmo mês do ano anterior
  cambio_medio_mes          numeric,          -- R$/US$ (compra) média dos dias úteis
  cambio_fim_mes            numeric,
  cambio_var_12m_pct        numeric,
  ipca_mensal               numeric,
  ipca_12m                  numeric,
  ipca_farma_mensal         numeric,
  ipca_farma_12m            numeric,
  spread_farma_vs_geral_pp  numeric,          -- ipca_farma_12m - ipca_12m (negativo = custo sobe mais que o preço do remédio)
  mes_completo              boolean not null, -- false para o mês corrente
  atualizado_em             timestamptz not null default now()
);

create table if not exists gold.momento_expansao (               -- P13
  data_referencia   date primary key,         -- último mês com todos os indicadores
  sinal_juros       text not null check (sinal_juros     in ('verde','amarelo','vermelho')),
  sinal_inflacao    text not null check (sinal_inflacao  in ('verde','amarelo','vermelho')),
  sinal_cambio      text not null check (sinal_cambio    in ('verde','amarelo','vermelho')),
  sinal_margem      text not null check (sinal_margem    in ('verde','amarelo','vermelho')),
  pontuacao         smallint not null,        -- verde +1, amarelo 0, vermelho -1 (de -4 a +4)
  leitura_geral     text not null check (leitura_geral   in ('Favorável','Neutro','Cautela')),
  texto_explicativo text not null,            -- frase pronta para o app, com os números
  calculado_em      timestamptz not null default now()
);
