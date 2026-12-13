-- Bronze: o JSON como veio da API (spec §4.1). Append-only: só insert, nunca apagar nem alterar.
create table if not exists bronze.api_respostas (
  id            bigint generated always as identity primary key,
  fonte         text        not null check (fonte in ('IBGE','BCB')),
  endpoint      text        not null,              -- ex.: /api/v3/agregados/6579/periodos/2026/variaveis/9324
  parametros    jsonb       not null,              -- ex.: {"agregado":"6579","variavel":"9324","periodo":"2026","localidades":"N6[all]"}
  url           text        not null,              -- URL completa chamada
  status_http   int         not null,
  payload       jsonb       not null,              -- resposta EXATAMENTE como veio
  payload_hash  text        generated always as (md5(payload::text)) stored,
  lote_id       uuid        not null,              -- execução que gravou (FK lógica para log_execucao)
  ingerido_em   timestamptz not null default now()
);
create unique index if not exists ux_api_respostas_url_hash on bronze.api_respostas (url, payload_hash);
create index if not exists ix_api_respostas_parametros on bronze.api_respostas using gin (parametros);

create table if not exists bronze.log_execucao (
  lote_id              uuid primary key,
  origem               text        not null check (origem in ('backfill','incremental','n8n','manual')),
  iniciado_em          timestamptz not null default now(),
  finalizado_em        timestamptz,
  status               text        not null default 'rodando' check (status in ('rodando','sucesso','erro')),
  qtd_chamadas         int         not null default 0,
  qtd_respostas_novas  int         not null default 0,
  mensagem             text
);
