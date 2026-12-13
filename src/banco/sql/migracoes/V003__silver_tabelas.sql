-- Silver: modelo estrela (spec §4.2). Todo fato guarda o bronze_id da resposta de origem.
create table if not exists silver.dim_regiao (
  regiao_id     smallint primary key,       -- 1..5 (IBGE)
  regiao_sigla  text not null unique,       -- N, NE, SE, S, CO
  regiao_nome   text not null
);

create table if not exists silver.dim_uf (
  uf_id      smallint primary key,          -- 11..53 (IBGE)
  uf_sigla   char(2)  not null unique,
  uf_nome    text     not null,
  regiao_id  smallint not null references silver.dim_regiao(regiao_id)
);

create table if not exists silver.dim_municipio (
  municipio_id               int primary key,     -- código IBGE de 7 dígitos
  municipio_nome             text not null,       -- sem o sufixo " - UF"
  uf_id                      smallint not null references silver.dim_uf(uf_id),
  regiao_imediata_nome       text,
  regiao_intermediaria_nome  text,
  eh_capital                 boolean not null default false
);

create table if not exists silver.dim_calendario (
  data        date primary key,
  ano         smallint not null,
  mes         smallint not null,
  ano_mes     date     not null,              -- 1º dia do mês
  trimestre   smallint not null,
  nome_mes    text     not null,              -- 'jan', 'fev', ...
  eh_fim_de_semana boolean not null
);

create table if not exists silver.dim_indicador (
  indicador_id    text primary key,           -- ex.: populacao_estimada
  nome            text not null,
  unidade         text not null,              -- pessoas, mil_reais, pct, pct_aa, brl_por_usd
  fonte           text not null check (fonte in ('IBGE','BCB')),
  codigo_origem   text not null,              -- agregado IBGE ou série SGS
  variavel        text,                       -- variável IBGE (null no BCB)
  categorias      jsonb not null default '{}',-- filtro de classificação, ex.: {"315":"7662"}
  periodicidade   text not null check (periodicidade in ('diaria','mensal','anual','censo')),
  granularidade   text not null check (granularidade in ('municipio','brasil'))
);

create table if not exists silver.fato_indicador_municipal (
  municipio_id  int      not null references silver.dim_municipio(municipio_id),
  indicador_id  text     not null references silver.dim_indicador(indicador_id),
  ano           smallint not null,            -- liga com dim_calendario.ano
  valor         numeric,                      -- NULL quando a API mandou '...', 'X', etc. ('-' na 9514 = 0; regra S3)
  bronze_id     bigint   not null references bronze.api_respostas(id),   -- RASTREABILIDADE
  atualizado_em timestamptz not null default now(),
  primary key (municipio_id, indicador_id, ano)
);

create table if not exists silver.fato_indicador_macro (
  data          date not null references silver.dim_calendario(data),   -- mensal = 1º dia do mês
  indicador_id  text not null references silver.dim_indicador(indicador_id),
  valor         numeric,
  bronze_id     bigint not null references bronze.api_respostas(id),    -- RASTREABILIDADE
  atualizado_em timestamptz not null default now(),
  primary key (data, indicador_id)
);
