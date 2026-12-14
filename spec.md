# SPEC — Especificação Técnica · Radar de Expansão (Farmácia)

| | |
|---|---|
| **Versão** | v1.7 — 13/12/2026 (ritmo = total do plano 2027, D-23) · v1.6 (Favorável só libera as 5 lojas no 2º mês seguido, D-22) · v1.5 (ritmo de abertura conforme o semáforo, D-21) · v1.4 (Top 5 recomendado por região imediata, D-20) · v1.3 (renda das famílias, aviso de PIB atípico e região do cliente: D-17 a D-19) · v1.2 (v1.1 + penalidade de diluição na nota, D-15; base de negócio e subagente de revisão; ambientes dev/oficial e migrations versionadas, D-16) |
| **Relacionados** | `prd.md` (o quê e por quê) · `agents.md` (regras para a IA) · `docs/REFERENCIA_APIS.md` (códigos e pegadinhas testados) · `docs/negocio/` (princípios de negócio PN-01 a PN-14, Datacast) |
| **Regra de ouro** | Mudou tabela, coluna, regra ou endpoint? **Atualize este arquivo no mesmo commit.** |

---

## 1. Arquitetura

```mermaid
flowchart LR
  subgraph Fontes
    IBGE[IBGE<br/>Localidades v1<br/>Agregados v3]
    BCB[BCB SGS<br/>432 · 10813]
  end
  subgraph Orquestracao[Orquestração]
    PY[Python<br/>src/ingestao<br/>backfill]
    N8N[n8n<br/>agendado segunda 06:30<br/>incremental]
  end
  subgraph Supabase[Supabase · PostgreSQL]
    B[(bronze<br/>api_respostas<br/>log_execucao)]
    S[(silver<br/>modelo estrela)]
    G[(gold<br/>tabelas por pergunta)]
  end
  APP[Streamlit Cloud<br/>src/app/app.py]

  IBGE --> PY
  BCB --> PY
  IBGE --> N8N
  BCB --> N8N
  PY -->|JSON íntegro| B
  N8N -->|JSON íntegro| B
  B -->|silver.fn_carregar_silver| S
  S -->|gold.fn_carregar_gold| G
  G -->|role app_leitura, só SELECT| APP
```

Versão texto (para quem não renderiza Mermaid):
```
IBGE / BCB ──► [Python backfill | n8n incremental] ──► bronze (jsonb íntegro)
                                                        │  silver.fn_carregar_silver()  (SQL no banco)
                                                        ▼
                                                     silver (dimensões + fatos, tipado, sem duplicados)
                                                        │  gold.fn_carregar_gold()      (SQL no banco)
                                                        ▼
                                                     gold (indicadores, ranking, macro, momento)
                                                        │  SELECT (role somente leitura)
                                                        ▼
                                                   Streamlit Cloud (link público)
```

**Decisão central (D-01):** as transformações bronze→silver→gold ficam em **funções SQL dentro do Postgres**. Assim o **mesmo código** é chamado pelo Python (`src/transformacao/executar.py`) e pelo **n8n** (nó Postgres), e o n8n roda de ponta a ponta **sem precisar de uma máquina com Python ligada**. Pandas entra na exploração, nas validações de qualidade e no app.

---

## 2. Stack

| Camada | Tecnologia | Observação |
|---|---|---|
| Linguagem | Python 3.11+ | `requests`, `pandas`, `sqlalchemy`, `psycopg2-binary`, `python-dotenv`, `tenacity` |
| Banco | Supabase (PostgreSQL) | Schemas `bronze`, `silver`, `gold` (+ `meta` para controle de migrations) no mesmo banco. **Dois alvos**: `dev` (projeto de testes) e `oficial` (projeto do grupo), escolhidos por `SUPABASE_ALVO` — ver `docs/AMBIENTES.md`. Conexão pelo **pooler (Session, porta 5432)** — a conexão direta do Supabase pode ser só IPv6, o que falha no Streamlit Cloud/n8n |
| Orquestração | n8n (Cloud em trial ou self-hosted via Docker) | Nós: Schedule Trigger, HTTP Request, Code, IF, Postgres |
| App | Streamlit ≥ 1.46 + Plotly | `st.connection(<alvo>, type="sql")` lendo `st.secrets`; tema em `.streamlit/config.toml`; direção visual em `docs/DESIGN_APP.md` |
| Qualidade | ruff + pytest | Config em `pyproject.toml`; ferramentas em `requirements-dev.txt`; aplicadas por hook do Claude Code e por `/validar` |
| Deploy | Streamlit Community Cloud | Entrada: `src/app/app.py` |
| Versionamento | Git + GitHub | Conventional Commits em pt-BR (ver `agents.md`) |
| IA | Claude (Projeto) + Claude Code | `CLAUDE.md` importa `agents.md`; prompts registrados em `prompts/`; subagente `.claude/agents/analista-negocio-farma.md` revisa ranking, textos e pitch contra `docs/negocio/` |

---

## 3. Fontes e endpoints

Detalhes, respostas de exemplo e todas as pegadinhas: `docs/REFERENCIA_APIS.md`.

### 3.1 IBGE
| indicador_id | Endpoint (sem host) | Parâmetros | Lote |
|---|---|---|---|
| (dimensões) | `/api/v1/localidades/regioes` | — | 1 chamada |
| (dimensões) | `/api/v1/localidades/estados` | — | 1 chamada |
| (dimensões) | `/api/v1/localidades/municipios` | `view=nivelado` | 1 chamada |
| (dimensões) | `/api/v1/localidades/regioes-metropolitanas` | — | 1 chamada (90 regiões, ≈ 92 KB) |
| `populacao_estimada` | `/api/v3/agregados/6579/periodos/{ano}/variaveis/9324` | `localidades=N6[all]` | 1 por ano disponível |
| `pib_mil_reais` | `/api/v3/agregados/5938/periodos/{ano}/variaveis/37` | `localidades=N6[all]` | 1 por ano disponível |
| `populacao_censo`, `area_km2` | `/api/v3/agregados/4714/periodos/2022/variaveis/93\|6318\|614` | `localidades=N6[all]` | 1 chamada (estático; ≈ 2 MB, ≈ 14 s — testado) |
| `populacao_60_mais_censo` | `/api/v3/agregados/9514/periodos/2022/variaveis/93` | `localidades=N6[N3[{uf}]]` · `classificacao=2[6794]\|286[113635]\|287[100362,93095,93096,93097,93098,49108,49109,60040,60041,6653]` | 1 por UF (27) |
| `renda_mensal_por_pessoa_censo` | `/api/v3/agregados/10295/periodos/2022/variaveis/13431` | `localidades=N6[all]` · `classificacao=2[6794]\|86[95251]\|58[95253]` (total de sexo, cor e idade) | 1 chamada (estático) |
| `ipca_mensal`, `ipca_12m`, `ipca_farma_mensal`, `ipca_farma_12m` | `/api/v3/agregados/7060/periodos/{AAAAMM\|...}/variaveis/63\|2265` | `localidades=N1[all]` · `classificacao=315[7169,7662]` | 1 por ano (2020→) |
| (controle) | `/api/v3/agregados/{6579\|5938\|7060}/periodos` | — | no backfill, os 6 agregados; no incremental, só estes 3. **Não** vai para a bronze |

### 3.2 BCB (SGS)
| indicador_id | Endpoint | Parâmetros | Lote |
|---|---|---|---|
| `selic_meta` | `/dados/serie/bcdata.sgs.432/dados` | `formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa` | 1 por ano-calendário, de 2020 ao ano corrente, sempre de **01/01 a 31/12** |
| `cambio_usd_compra` | `/dados/serie/bcdata.sgs.10813/dados` | idem | idem |

- **Data final fixa em 31/12**, e não "hoje": a data faz parte da URL, que é chave da bronze (§4.1). Com "hoje", reexecutar em outro dia gravaria o ano de novo mesmo sem novidade. No ano corrente, cotação nova ainda gera uma versão nova do ano (o dólar, a cada dia útil), e a silver usa a mais recente (S7). A Selic traz datas futuras; a silver descarta (S8). Vale para o backfill; o incremental tem janela própria (§7).
- **Janela sem dados** = HTTP 404 com `Value(s) not found` (ex.: dólar nos primeiros dias de janeiro). Só é aviso (em `log_execucao.mensagem`) para o dólar, no ano corrente e em janeiro; em qualquer outro caso é erro. A Selic tem valor todo dia.

### 3.3 Como lidamos com o limite da API do IBGE (D-02)
1. **Nunca** pedir `periodos/all` com `N6[all]` (testado: HTTP 500 genérico).
2. Lote padrão: **1 período × 1 variável × todos os municípios** (≈ 5,6 mil valores, ≈ 680 KB, < 1 s).
3. Tabela 9514 (10 categorias de idade): **1 UF por chamada**. A 10295 também tem classificação, mas pede só os totais e cabe em uma chamada.
4. Até **3 tentativas** por chamada, com esperas de 2 s e 4 s, só para o que pode passar sozinho (rede, 429, 5xx, tempo esgotado). Se o lote `N6[all]` ainda falhar com 5xx ou tempo esgotado, o cliente **cai para lotes por UF** (`N6[N3[uf]]`) daquele período e segue; UF que falhar é listada no erro, e 3 UFs seguidas com falha encerram a busca. Erro 4xx para na hora.
5. Pausa de 0,5 s entre chamadas; `timeout=60`.
6. Na carga completa, um pedido que falha (IBGE ou BCB) **não impede os outros**. O lote fecha como `erro` com a lista do que faltou, o comando devolve 1 e a silver não é carregada. Depois de 3 falhas temporárias seguidas, o resto daquela API é pulado.
7. **Nomes de município vindos dos agregados não são confiáveis** (a mesma tabela devolveu "Campinas (SP)" numa consulta e "Alta Floresta D'Oeste - RO" em outra). Use sempre o **código** e pegue o nome da `dim_municipio`.

---

## 4. Modelo de dados

### 4.1 Bronze — o cofre (append-only, nunca apagar)

```sql
create schema if not exists bronze;
create schema if not exists silver;
create schema if not exists gold;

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
```

Regras da bronze:
- Só respostas **HTTP 200 com uma lista JSON não vazia** entram em `api_respostas` (um objeto de erro travaria a view do §5.1 e não poderia ser apagado); erros vão para `log_execucao.mensagem`.
- Inserção sempre com `on conflict (url, payload_hash) do nothing` → **reexecutar não duplica**; se o IBGE revisar um número, o payload muda, o hash muda e a nova versão é guardada (histórico preservado).
- `url` é gravada sempre na forma **legível** (`N6[all]`, `93|6318`; nunca `%5B` ou `%7C`), no Python e no n8n. Ela faz parte da chave: com formas diferentes, a mesma resposta entraria duas vezes.
- Exceção ao append-only: `log_execucao` recebe `update` para fechar o lote (status, contagens e fim). `api_respostas` nunca.
- `parametros` sempre traz: IBGE → `agregado`, `variavel`, `periodo`, `localidades`, `classificacao` (se houver); BCB → `serie`, `dataInicial`, `dataFinal`; localidades → `recurso`.

### 4.2 Silver — modelo estrela

```
                     dim_regiao
                         │ 1
                         │ N
 dim_calendario       dim_uf
   │ 1                   │ 1
   │                     │ N
   │ N               dim_municipio ──1──┐
 fato_indicador_macro                    │ N
   │ N                         fato_indicador_municipal
   └──1── dim_indicador ──1──────────────┘ N
```

```sql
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
  regiao_imediata_id         int,                 -- V006; a chave é o código: há 510 regiões e 508 nomes
  regiao_imediata_nome       text,
  regiao_intermediaria_nome  text,
  eh_capital                 boolean not null default false,
  regioes_metropolitanas     text[] not null default '{}'   -- V005; nomes do IBGE (39 municípios estão em 2)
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
```

**Carga fixa de `silver.dim_indicador`:**
| indicador_id | fonte | codigo_origem | variavel | categorias | periodicidade | granularidade | unidade |
|---|---|---|---|---|---|---|---|
| populacao_estimada | IBGE | 6579 | 9324 | {} | anual | municipio | pessoas |
| pib_mil_reais | IBGE | 5938 | 37 | {} | anual | municipio | mil_reais |
| populacao_censo | IBGE | 4714 | 93 | {} | censo | municipio | pessoas |
| area_km2 | IBGE | 4714 | 6318 | {} | censo | municipio | km2 |
| populacao_60_mais_censo | IBGE | 9514 | 93 | {"287": "60+ (soma de 9 categorias)"} | censo | municipio | pessoas |
| renda_mensal_por_pessoa_censo | IBGE | 10295 | 13431 | {} | censo | municipio | reais |
| ipca_mensal | IBGE | 7060 | 63 | {"315":"7169"} | mensal | brasil | pct |
| ipca_12m | IBGE | 7060 | 2265 | {"315":"7169"} | mensal | brasil | pct |
| ipca_farma_mensal | IBGE | 7060 | 63 | {"315":"7662"} | mensal | brasil | pct |
| ipca_farma_12m | IBGE | 7060 | 2265 | {"315":"7662"} | mensal | brasil | pct |
| selic_meta | BCB | 432 | — | {} | diaria | brasil | pct_aa |
| cambio_usd_compra | BCB | 10813 | — | {} | diaria | brasil | brl_por_usd |

**Capitais (seed fixo, 27 códigos validados na API de localidades em 13/12/2026).** Ficam na view `silver.vw_capitais (municipio_id)`, criada em `R11__silver_seeds.sql`; a carga da silver usa para preencher `dim_municipio.eh_capital` (regra S1):
`1100205, 1200401, 1302603, 1400100, 1501402, 1600303, 1721000, 2111300, 2211001, 2304400, 2408102, 2507507, 2611606, 2704302, 2800308, 2927408, 3106200, 3205309, 3304557, 3550308, 4106902, 4205407, 4314902, 5002704, 5103403, 5208707, 5300108`

### 4.3 Gold — uma tabela por grupo de perguntas

```sql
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
  atualizado_em           timestamptz not null default now(),
  ano_renda                     smallint,    -- V005: ano do Censo da renda (hoje 2022)
  renda_mensal_por_pessoa_reais numeric,     -- V005: renda do domicílio ÷ moradores, média
  pib_pc_vs_mediana_uf          numeric,     -- V005: 3,0 = 3 vezes a mediana do estado
  pib_atipico                   boolean      -- V005: acima do limite de aviso_pib_atipico
);

create table if not exists gold.ranking_expansao (               -- P1, P2, P6, P7, P9
  municipio_id            int primary key,
  municipio_nome          text not null,
  uf_sigla                char(2) not null,
  regiao_nome             text not null,
  elegivel                boolean not null,
  motivo_inelegibilidade  text,              -- capital | regiao_atual_do_cliente | fora_da_faixa | dados_insuficientes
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
  versao_metodologia      text not null,     -- ex.: 'v1.5'
  calculado_em            timestamptz not null default now(),
  renda_mensal_por_pessoa_reais numeric,     -- V005
  pib_atipico                   boolean,     -- V005: só aviso, não muda a nota (PRD §5.3.1)
  regiao_imediata_id            int,         -- V006
  regiao_imediata_nome          text,        -- V006
  posicao_recomendada           int          -- V006: 1 a 5 no Top 5 recomendado; nula fora dele (PRD §5.7)
);

create table if not exists gold.metodologia_ranking (            -- P7, P9 e página "Como calculamos"
  perfil           text not null check (perfil in ('proximidade','pesos_iguais','premium')),
  item_id          text not null,             -- crescimento, envelhecimento, renda, densidade, escala, filtro_populacao, filtro_capital, filtro_regiao_cliente, filtro_dados, penalidade_diluicao, aviso_pib_atipico, recomendacao_lojas, recomendacao_por_regiao, ritmo_neutro, ritmo_cautela
  item_tipo        text not null check (item_tipo in ('criterio','filtro','ajuste','aviso','recomendacao')),   -- 'aviso' na V005, 'recomendacao' na V006
  descricao        text not null,
  indicador_fonte  text,                      -- ex.: 'IBGE 6579 var 9324 + IBGE 4714 var 93'
  peso             numeric,                   -- só para critérios; soma = 1 por perfil
  valor_min        numeric,                   -- só para filtros
  valor_max        numeric,                   -- no aviso_pib_atipico, o limite (3 vezes a mediana); nos itens recomendacao_*, 5 lojas e 1 por região
  valor_texto      text,                      -- V005: no filtro_regiao_cliente, o nome da região no IBGE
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
  calculado_em      timestamptz not null default now(),
  lojas_recomendadas_agora smallint,          -- V007: total de lojas do plano 2027, com as já abertas (PRD §5.6); em Cautela, 1 ou nenhuma
  leitura_mes_anterior text check (leitura_mes_anterior in ('Favorável','Neutro','Cautela'))  -- V008: nula se faltar dado naquele mês
);
```

---

## 5. Regras de transformação — bronze → silver (`silver.fn_carregar_silver()`)

### 5.1 Achatar o JSON do IBGE (uma view genérica)
```sql
create or replace view silver.vw_ibge_agregados_achatado as
select
  b.id                                  as bronze_id,
  b.ingerido_em,
  (b.parametros->>'agregado')::int      as agregado,
  (v->>'id')::int                       as variavel,
  coalesce((select jsonb_object_agg(c->>'id', k.key)
              from jsonb_array_elements(r->'classificacoes') c
              cross join lateral jsonb_each(c->'categoria') k), '{}'::jsonb) as categorias,
  (s->'localidade'->>'id')              as localidade_id,
  (s->'localidade'->'nivel'->>'id')     as nivel,
  p.key                                 as periodo,
  case
    when p.value ~ '^-?\d+(\.\d+)?$' then p.value::numeric
    when p.value = '-' and (b.parametros->>'agregado')::int = 9514 then 0   -- 9514: '-' = ninguém na faixa de idade
  end                                   as valor   -- '...', '..', 'X' (e '-' fora da 9514) → NULL
from bronze.api_respostas b
cross join lateral jsonb_array_elements(b.payload)     v
cross join lateral jsonb_array_elements(v->'resultados') r
cross join lateral jsonb_array_elements(r->'series')     s
cross join lateral jsonb_each_text(s->'serie')           p
where b.fonte = 'IBGE'
  and b.endpoint like '/api/v3/agregados/%'
offset 0;   -- calcula as colunas antes de qualquer ordenação de fora (ver abaixo)
```
**Por que o `offset 0`:** sem ele, um `group by` ou `order by` sobre a view carrega o JSON inteiro em cada linha e estoura o disco temporário do Supabase (testado em 13/12/2026: `No space left on device`). Com ele, abrir toda a bronze leva cerca de 4 s. Não remover.

**Ao usar a view em outra consulta:** abra uma vez num CTE `materialized` e só depois cruze com outras tabelas. Cruzando direto, o Postgres reabre o JSON para cada linha da outra tabela (na carga da silver: ~27 s contra ~5 s; o Supabase corta em 2 min).

### 5.2 Achatar o JSON do BCB
```sql
create or replace view silver.vw_bcb_achatado as
select
  b.id                                   as bronze_id,
  b.ingerido_em,
  (b.parametros->>'serie')::int          as serie,
  to_date(e->>'data', 'DD/MM/YYYY')      as data,
  case when e->>'valor' ~ '^-?\d+(\.\d+)?$' then (e->>'valor')::numeric end as valor
from bronze.api_respostas b
cross join lateral jsonb_array_elements(b.payload) e
where b.fonte = 'BCB'
offset 0;
```

### 5.3 Regras (todas idempotentes, via `insert ... on conflict do update`)
| # | Regra |
|---|---|
| S1 | **Dimensões** vêm dos payloads de localidades mais recentes (`distinct on` pelo `ingerido_em desc`). `municipio_nome` = `municipio-nome` do modo nivelado. `uf_id`/`regiao_id` = códigos IBGE. `eh_capital` = código em `silver.vw_capitais` (§4.2). `regioes_metropolitanas` = nomes, sem repetir, das regiões em que o município aparece em `regioes-metropolitanas` (lista vazia se nenhuma) |
| S2 | `dim_calendario` = `generate_series('2001-01-01', '2027-12-31', '1 day')` (estender quando necessário) |
| S3 | **Valores ausentes**: qualquer texto que não case com `^-?\d+(\.\d+)?$` vira `NULL`. **Exceção:** na tabela 9514, `-` significa zero (ninguém na faixa de idade) e vira `0` (já feito nas views; prova em `notebooks/01_exploracao_apis.ipynb` §3.4) |
| S4 | **Tipos**: `municipio_id` = `int` (7 dígitos); valores = `numeric`; períodos IBGE anuais = `smallint`; mensais `AAAAMM` → `to_date(periodo,'YYYYMM')`; datas BCB `dd/MM/aaaa` → `date` |
| S5 | **Mapeamento indicador**: linha da view → `indicador_id` por (`agregado`, `variavel`, `categorias`) conforme `dim_indicador` |
| S6 | `populacao_60_mais_censo` = **soma** das 9 categorias de idade 60+ da tabela 9514 por município (NULL se faltar alguma); `bronze_id` = o do payload da UF. Nas outras tabelas só pode vir 1 valor por município e ano: com mais de um (categorias misturadas), grava NULL |
| S7 | **Duplicados**: se a mesma chave (município, indicador, ano) / (data, indicador) aparecer em mais de um payload, vale o **mais recente** (`distinct on ... order by ingerido_em desc, bronze_id desc`). **Limitação:** se o IBGE publicar um valor, mudar e depois voltar ao anterior, a volta não é percebida, porque a bronze já tem aquela resposta (§4.1) |
| S8 | **Selic**: só entra data até hoje (a série traz datas futuras). "Hoje" é a data de São Paulo, `(now() at time zone 'America/Sao_Paulo')::date`: o banco usa UTC, e depois das 21h `current_date` já é amanhã |
| S9 | Só entram municípios presentes em `dim_municipio` (integridade); linhas órfãs vão para a contagem `rejeitados` no retorno da função |
| S10 | A função retorna uma tabela `(etapa, linhas_inseridas, linhas_atualizadas, rejeitados)` para o log |

## 6. Regras de transformação — silver → gold (`gold.fn_carregar_gold()`)

**Ordem no pipeline:** silver → checagens Q1, Q2, Q3, Q5, Q8, Q10 e Q16 → gold → demais checagens. Se uma das primeiras falhar, a gold não é recarregada e o app continua com a versão anterior. Essa trava está no Python; o n8n ainda precisa dela (T11). A própria função também para, sem trocar nada, se faltar peso, faixa, penalidade ou limite do aviso na metodologia, se a região do cliente não existir na lista do IBGE, se faltar mês de IPCA no período do PIB, se o ranking sair vazio, ou se a recomendação sair incompleta.

Executa em **uma transação**: `truncate` + `insert` de 4 tabelas gold (volume pequeno → recarga completa é mais simples e segura). A `metodologia_ranking` é carga fixa do `R12__gold_seeds.sql` (§6.3) e a função **nunca** a trunca: o `migrar` só a repõe quando o arquivo muda.

### 6.1 `gold.indicadores_municipio`
| Coluna | Regra |
|---|---|
| `ano_populacao` | `max(ano)` de `populacao_estimada` com valor não nulo (hoje **2026**) — **nunca fixar o ano no código** |
| `populacao` | `populacao_estimada` em `ano_populacao` |
| `populacao_censo_2022` | `populacao_censo` (4714 var 93) |
| `cresc_pop_aa_pct` | `(power(populacao / populacao_censo_2022, 1.0 / (ano_populacao - ano_censo)) - 1) * 100`, com `ano_censo` = `max(ano)` de `populacao_censo` (hoje 2022) — **D-03**: só a partir do Censo 2022 (mesma base metodológica) |
| `cresc_pop_total_pct` | `(populacao / populacao_censo_2022 - 1) * 100` |
| `area_km2` | `area_km2` (4714 var 6318, Censo 2022) |
| `densidade_hab_km2` | `populacao / area_km2` (população atual sobre a área — mais atual que a densidade publicada em 2022) |
| `ano_pib` | `max(ano)` de `pib_mil_reais` (hoje **2023**) |
| `populacao_ref_pib` | **D-04**: população do **mesmo ano do PIB**. Ordem: (1) `populacao_estimada` do `ano_pib`, se existir; (2) se `ano_pib` é o ano do Censo, `populacao_censo`; (3) senão, valor entre o Censo e a **primeira estimativa depois do PIB**, com crescimento igual todo ano: `censo * power(depois / censo, (ano_pib - ano_censo) / (ano_depois - ano_censo))`. Hoje (PIB 2023, estimativa 2024) isso é a média geométrica `sqrt(censo_2022 * estimada_2024)` |
| `pib_per_capita_reais` | `pib_mil_reais * 1000 / populacao_ref_pib` |
| `pib_pc_vs_media_uf` | `pib_per_capita_reais / avg(pib_per_capita_reais) over (partition by uf_sigla)` — média simples entre municípios da UF |
| `ano_pib_base` / `pib_mil_reais_base` | `ano_pib - 4` (hoje 2019) e o PIB desse ano |
| `ipca_acum_periodo_pct` | `(exp(sum(ln(1 + ipca_mensal/100))) - 1) * 100` para os meses de **jan/(ano_pib_base+1) a dez/ano_pib** (hoje jan/2020–dez/2023, todos disponíveis na tabela 7060). Faltando algum dos 48 meses, a função para com erro: sem isso, o alerta sumiria de todas as cidades |
| `cresc_pib_real_aa_pct` | `(power((pib_mil_reais / pib_mil_reais_base) / (1 + ipca_acum_periodo_pct/100), 1.0/4) - 1) * 100` — **D-12**. NULL se um dos PIBs não for positivo |
| `alerta_diluicao` | `cresc_pop_aa_pct > cresc_pib_real_aa_pct` (NULL se faltar um dos dois). Janelas diferentes (população 2022→atual; PIB 2019→2023) porque cada uma é a tendência recente mais confiável da sua série — limitação explicada no app |
| `pct_pop_60_mais` | `populacao_60_mais_censo / populacao_censo * 100` |
| `ano_renda` / `renda_mensal_por_pessoa_reais` | `max(ano)` de `renda_mensal_por_pessoa_censo` (hoje 2022) e o valor desse ano: renda mensal do domicílio dividida pelos moradores, média, em reais de 2022 — **D-17** |
| `pib_pc_vs_mediana_uf` | `pib_per_capita_reais` ÷ mediana do `pib_per_capita_reais` dos municípios da UF |
| `pib_atipico` | `pib_pc_vs_mediana_uf` > `valor_max` do item `aviso_pib_atipico` (hoje 3). NULL sem PIB — **D-18** |
| `faixa_populacional` | `<50 mil` · `50–100 mil` · `100–250 mil` · `250–500 mil` · `>500 mil` |

### 6.2 `gold.ranking_expansao`
1. **Elegibilidade** (ordem de checagem → primeiro motivo que falhar):
   `eh_capital` → `capital`; `valor_texto` do item `filtro_regiao_cliente` em `dim_municipio.regioes_metropolitanas` → `regiao_atual_do_cliente` (**D-19**); `populacao` fora de **[50.000, 500.000]** → `fora_da_faixa`; qualquer um de `cresc_pop_aa_pct`, `pct_pop_60_mais`, `renda_mensal_por_pessoa_reais`, `densidade_hab_km2`, `populacao` nulo → `dados_insuficientes`.
   Parâmetros lidos de `gold.metodologia_ranking` (linhas `filtro_*` do perfil `proximidade`), não fixos no código.
2. **Notas** (só elegíveis): `round(100 * percent_rank() over (order by <indicador>), 1)` para cada um dos 5 critérios (`crescimento`, `envelhecimento`, `renda`, `densidade`, `escala`). `nota_renda` usa `renda_mensal_por_pessoa_reais`, não o PIB.
3. **Nota base** (perfil `proximidade`): `0.30*nota_crescimento + 0.20*nota_envelhecimento + 0.20*nota_renda + 0.15*nota_densidade + 0.15*nota_escala` (pesos lidos de `gold.metodologia_ranking`). Guardada **sem arredondar**: só a `nota_final` é arredondada.
4. **Penalidade de diluição (D-15)**: `fator_penalidade = case when alerta_diluicao then 1 - <fator do item penalidade_diluicao> else 1 end` (hoje `1 - 0.10 = 0.90`); `nota_final = round(nota_base * fator_penalidade, 1)`. `alerta_diluicao` NULL → sem desconto.
5. **Posições**: `rank() over (order by nota_final desc, populacao desc)` (nacional) e `... partition by uf_sigla` (estado). `posicao_sem_penalidade` = a mesma regra sem o fator: `round(nota_base, 1) desc, populacao desc`. Todas as posições comparam notas com 1 casa; o simulador do app deve fazer igual, arredondando o meio para cima (`Decimal` com `ROUND_HALF_UP`): o `round` do Python arredonda 82,25 para 82,2, e o banco, para 82,3.
6. **Robustez**: `posicao_pesos_iguais` = mesma conta (com penalidade) usando os pesos do perfil `pesos_iguais` (0,20 cada).
7. `alerta_diluicao`, `pib_atipico` e `densidade_hab_km2` copiados de `indicadores_municipio` para exibição e para o simulador.
8. Inelegíveis: notas, fator e posições `NULL`, motivo preenchido. **Elegibilidade não depende do alerta** (o alerta só ajusta a nota).
9. **Top 5 recomendado (D-20)**, depois das posições prontas: `row_number()` dentro de cada `regiao_imediata_id`, por `posicao_nacional` (e `municipio_id`, se empatar); ficam as que estão até o limite do item `recomendacao_por_regiao` (hoje 1); numeradas de novo por `posicao_nacional`, as primeiras `recomendacao_lojas` (hoje 5) recebem `posicao_recomendada`. Notas e posições não mudam.

### 6.3 `gold.metodologia_ranking`
Carga fixa (seed) com os critérios, pesos, filtros, o ajuste `penalidade_diluicao` (`item_tipo = 'ajuste'`, `fator = 0.10`, `principio = 'PN-02'`) e as justificativas do `prd.md` §5, **uma linha por (perfil, item)** para os perfis `proximidade` (oficial), `pesos_iguais` e `premium` (tabela do `prd.md` §5.5). Filtros e penalidade repetidos nos três perfis. Cada linha leva o `principio` de negócio de origem (PN-xx). `versao = 'v1.5'`. O item `filtro_regiao_cliente` guarda a região em `valor_texto`, e o `aviso_pib_atipico` (`item_tipo = 'aviso'`), o limite em `valor_max`. Os itens `recomendacao_lojas` e `recomendacao_por_regiao` (`item_tipo = 'recomendacao'`) guardam 5 e 1 em `valor_max`; `ritmo_neutro` (2) e `ritmo_cautela` (0 a 1), as lojas para abrir agora. Mudou peso ou fator no PRD → muda aqui → muda `versao`.

### 6.4 `gold.contexto_macro`
| Coluna | Regra |
|---|---|
| `ano_mes` | todos os meses de 2020-01 até o mês corrente |
| `selic_meta_fim_mes` | valor de `selic_meta` no **último dia do mês ≤ hoje** |
| `selic_var_12m_pp` | `selic_meta_fim_mes - lag(selic_meta_fim_mes, 12)` |
| `cambio_medio_mes` / `cambio_fim_mes` | média / último dia útil de `cambio_usd_compra` no mês |
| `cambio_var_12m_pct` | `(cambio_medio_mes / lag(cambio_medio_mes, 12) - 1) * 100` |
| `ipca_*` | direto da silver (mensal e 12m vêm prontos do IBGE — variável 2265) |
| `spread_farma_vs_geral_pp` | `ipca_farma_12m - ipca_12m` |
| `mes_completo` | `ano_mes` antes do mês atual, na data de São Paulo (S8): `date_trunc('month', now() at time zone 'America/Sao_Paulo')` |

### 6.5 `gold.momento_expansao`
Uma linha para o **último mês completo com Selic, câmbio, IPCA e IPCA farma**. Regras dos 4 sinais e da pontuação no `prd.md` §5.6 (limites em constantes nomeadas no SQL, com comentário):
- `sinal_inflacao` compara `ipca_12m` com o teto (4,5%) e com o `ipca_12m` de **3 meses antes** para saber se acelera ou desacelera.
- `sinal_margem` usa `spread_farma_vs_geral_pp` (≥ 0 verde; de −2 a 0 amarelo; abaixo de −2 vermelho, como no PRD).
- `pontuacao` = soma (verde +1, amarelo 0, vermelho −1); `leitura_geral`: ≥ +2 Favorável, ≤ −2 Cautela, senão Neutro.
- `leitura_mes_anterior` (D-22): a leitura do mês logo antes, pelo calendário, refeita com os dados de hoje. Se faltar dado naquele mês, fica nula e conta como "não confirmou".
- `lojas_recomendadas_agora` (D-21 e D-22): Favorável **nos dois meses** → item `recomendacao_lojas` (5); Favorável só no mês atual → `ritmo_neutro` (2), e o texto diz que falta confirmar; Neutro → `ritmo_neutro` (2); Cautela → `ritmo_cautela` (1, o máximo). Quais lojas: `posicao_recomendada <= lojas_recomendadas_agora`. A função para se um item faltar ou se a leitura pior mandar abrir mais que a melhor.

`texto_explicativo` (exemplo de formato; os números do exemplo são ilustrativos, o texto real usa os da gold): *"Selic em 13,75% (−1,25 p.p. em 12 meses): crédito mais barato, mas ainda caro — o payback de uma loja nova fica mais longo. IPCA 12m em 4,82%, acima do teto de 4,5%. Remédio subiu 3,34% em 12 meses, 1,48 p.p. abaixo da inflação geral: custos sobem mais rápido que o preço. Dólar +X% em 12 meses. Leitura: Neutro — ter 2 lojas no total do plano, contando as já abertas: as primeiras da lista recomendada. Reavaliar no 2º semestre."* Na leitura **Cautela**, o texto diz explicitamente **segurar o caixa**: no máximo 1 loja no total, ou nenhuma. Nas três leituras, o texto diz que o número conta as lojas já abertas (D-23).

---

## 7. Carga de dados novos (incremental) — D-05

**Marca d'água** = último período salvo na **silver**, por indicador:
```sql
create or replace view silver.vw_ultimo_periodo as
select indicador_id, max(ano)::text as ultimo_periodo from silver.fato_indicador_municipal group by indicador_id
union all
select indicador_id, to_char(max(data), 'YYYY-MM-DD') from silver.fato_indicador_macro group by indicador_id;
```

| Fonte | Como detectar novidade | O que buscar |
|---|---|---|
| IBGE 6579 / 5938 | `GET /agregados/{id}/periodos` → períodos **maiores** que o `ultimo_periodo` | só os anos novos (1 chamada por ano, `N6[all]`) |
| IBGE 7060 | idem (formato `AAAAMM`) | os meses novos numa chamada `periodos/AAAAMM|AAAAMM` |
| BCB 432 / 10813 | `ultimo_periodo` (data) | `dataInicial = ultimo_periodo` (sobreposição de 1 dia, segura pelo upsert) até hoje (janela curta; a regra de 31/12 do §3.2 é só do backfill) |
| Censo 2022 / localidades | estático | só no backfill (localidades pode ser refeito mensalmente) |

Depois de gravar na bronze: `select * from silver.fn_carregar_silver();` e `select * from gold.fn_carregar_gold();` — **sempre**, mesmo sem novidade (barato e garante consistência).

---

## 8. Matriz pergunta (PRD) → tabela gold → tela

| Pergunta | Tabela gold | Colunas-chave | Tela |
|---|---|---|---|
| P1 Top 5 para 2027 | ranking_expansao | posicao_recomendada, regiao_imediata_nome, posicao_nacional, posicao_uf, nota_* | Ranking |
| P2 Top 10 por estado/região | ranking_expansao | posicao_uf, uf_sigla, regiao_nome | Ranking (filtros) |
| P3 Mais cresceram | indicadores_municipio | cresc_pop_aa_pct, faixa_populacional | Ranking / Município |
| P4 Mais idosos | indicadores_municipio | pct_pop_60_mais | Ranking / Município |
| P5 PIB pc acima da média da UF | indicadores_municipio | pib_pc_vs_media_uf | Município |
| P6 Região que concentra o Top 50 | ranking_expansao | regiao_nome, posicao_nacional | Ranking (resumo) |
| P7 Por que essa posição | ranking_expansao + metodologia_ranking | nota_*, peso, justificativa | Município / Como calculamos |
| P8 Diluição de renda | indicadores_municipio + ranking_expansao | cresc_pop_aa_pct, cresc_pib_real_aa_pct, alerta_diluicao, pib_atipico, pib_pc_vs_mediana_uf, fator_penalidade, posicao_sem_penalidade | Ranking (alerta) / Município |
| P9 E se fosse premium? | ranking_expansao + metodologia_ranking | nota_* × pesos do perfil `premium`, alerta_diluicao × fator | Simulador de pesos |
| P10 Selic | contexto_macro | selic_meta_fim_mes, selic_var_12m_pp | Cenário |
| P11 Inflação geral e farma | contexto_macro | ipca_12m, ipca_farma_12m, spread_farma_vs_geral_pp | Cenário |
| P12 Dólar | contexto_macro | cambio_medio_mes, cambio_var_12m_pct | Cenário |
| P13 Expandir agora? | momento_expansao | sinal_*, pontuacao, leitura_geral, leitura_mes_anterior, lojas_recomendadas_agora, texto_explicativo | Cenário (semáforo) |

---

## 9. Rastreabilidade gold → silver → bronze (prova para a avaliação)

```sql
-- Exemplo: de onde veio a população e o PIB de um município da gold?
select g.municipio_nome, g.populacao, g.pib_mil_reais,
       f.indicador_id, f.ano, f.valor, f.bronze_id,
       b.fonte, b.url, b.ingerido_em,
       jsonb_path_query_first(b.payload, '$[*].resultados[*].series[*] ? (@.localidade.id == $id)',
                              jsonb_build_object('id', g.municipio_id::text)) as trecho_json_original
from gold.indicadores_municipio g
join silver.fato_indicador_municipal f
  on f.municipio_id = g.municipio_id
 and ((f.indicador_id = 'populacao_estimada' and f.ano = g.ano_populacao)
   or (f.indicador_id = 'pib_mil_reais'      and f.ano = g.ano_pib))
join bronze.api_respostas b on b.id = f.bronze_id
where g.municipio_id = 3509502;   -- Campinas-SP (troque à vontade)
```

---

## 10. Qualidade de dados (checagens automáticas em `src/transformacao/validacoes.py`)

| # | Checagem | Esperado |
|---|---|---|
| Q1 | Municípios em `dim_municipio` | = nº de municípios da API de localidades (hoje 5.571), cada um com o código de região imediata da API |
| Q2 | Linhas de `populacao_estimada` no ano mais recente | ≥ 5.570 |
| Q3 | Linhas de `pib_mil_reais` no ano mais recente | ≥ 5.569 |
| Q4 | Elegíveis com os 5 critérios preenchidos | ≥ 99%; nenhuma capital nem município da região do cliente entre elas |
| Q5 | Soma dos pesos das linhas `criterio` em `metodologia_ranking`, **por perfil** | = 1,00 nos 3 perfis, com os **5 critérios** presentes; 1 linha `penalidade_diluicao` por perfil com `fator` entre 0 e 0,5; 1 linha `filtro_populacao` por perfil com mínimo < máximo; 1 linha `aviso_pib_atipico` com limite; os 4 itens de recomendação (`recomendacao_*` e `ritmo_*`) com valor ≥ 1; região do `filtro_regiao_cliente` com ≥ 39 municípios na silver (a lista do IBGE veio inteira) |
| Q6 | `pct_pop_60_mais` | entre 0 e 100; sem nulos entre elegíveis; média do Brasil a até 1 p.p. de 15,8% (60+ no Censo 2022: 32,1 de 203,1 milhões). Renda média do Brasil, ponderada pela população, a até 1% de R$ 1.638: pega a troca pela mediana (R$ 1.046) ou por um só sexo |
| Q7 | `nota_final` | entre 0 e 100; sem nulos entre elegíveis |
| Q8 | Duplicados nas PKs da silver | 0 |
| Q9 | `contexto_macro` desde 2020-01 e data do semáforo | 0 meses faltando ou sem dado (só o IPCA do último mês fechado pode faltar: sai perto do dia 10); variações de 12 meses e spread refeitos por outro caminho; `momento_expansao.data_referencia` com até 2 meses de atraso |
| Q10 | Selic com data futura na silver (hoje = data de São Paulo, S8) | 0 |
| Q11 | Reexecutar o pipeline | contagens idênticas (idempotência) |
| Q12 | `area_km2` e `densidade_hab_km2` | > 0 para todos os municípios com Censo 2022, que são ≥ 5.570 |
| Q13 | `ipca_acum_periodo_pct` | mesmo valor para todos os municípios (é nacional) e a até 0,1 p.p. do acumulado oficial: o `ipca_12m` de dezembro de cada ano do período, encadeado |
| Q14 | Notas, alerta e penalidade | `nota_base` = soma de peso × nota; quem tem valor maior não tem nota menor; `alerta_diluicao` = população crescendo mais que o PIB real; `nota_final = round(nota_base * fator_penalidade, 1)` em 100% dos elegíveis; `fator_penalidade = 0,90` ⇔ `alerta_diluicao = true`; `pib_atipico` com a mediana do estado refeita; `versao_metodologia` igual à da metodologia em vigor; `posicao_nacional` e `posicao_uf` refeitas a partir da `nota_final`. Refeito por outro caminho, não só relido |
| Q15 | Alcance do alerta (informativo, não bloqueia) | imprimir % de elegíveis com alerta, quantos do Top 10 a penalidade troca. (O peso do agro no PIB não é medido: a bronze só tem o PIB total.) Se o alerta pegar menos de 5% ou mais de 60% dos elegíveis, ou trocar > 3 do Top 10, **revisar com o squad** (PRD §5.3) |
| Q16 | Municípios por ano em `populacao_estimada` e `pib_mil_reais`, em **todos** os anos | ≥ 5.570 linhas e ≥ 5.550 com valor por ano, sem ano faltando no meio (fora 2007, 2010, 2022 e 2023 da população, que o IBGE não publicou). Pega ano perdido ou pela metade, que Q2 e Q3 só veem no mais recente. E os 4 indicadores do Censo (população, 60+, área e renda) com ≥ 5.570 valores: sem eles, um estado sumiria do ranking |
| Q17 | Top 5 recomendado e ritmo | tantas cidades quantas em `recomendacao_lojas`, todas elegíveis e na ordem do ranking; nenhuma região imediata acima do limite; toda cidade pulada tem, na lista, uma melhor da mesma região; região da gold igual à da silver; `data_referencia` é o mês válido mais recente; `leitura_geral` e `leitura_mes_anterior` refeitas a partir do `contexto_macro`; `lojas_recomendadas_agora` e o texto iguais ao item da metodologia para as duas leituras |

---

## 11. n8n — workflow `radar_expansao_semanal`

| # | Nó | Configuração |
|---|---|---|
| 1 | **Schedule Trigger** | Toda **segunda-feira 06:30** (fuso `America/Sao_Paulo`) |
| 2 | **Postgres** – iniciar lote | `insert into bronze.log_execucao (lote_id, origem) values (gen_random_uuid(), 'n8n') returning lote_id;` |
| 3 | **Postgres** – marcas d'água | `select * from silver.vw_ultimo_periodo;` |
| 4 | **HTTP Request** ×3 | `/api/v3/agregados/{6579,5938,7060}/periodos` |
| 5 | **Code** | Compara períodos da API × marcas d'água e monta a lista de chamadas novas (URL na forma legível do §4.1, endpoint, parâmetros) — IBGE e BCB |
| 6 | **IF** | Há chamadas? Se não, pula para o nó 9 |
| 7 | **HTTP Request** (loop) | Executa cada chamada. **Formato da resposta = Texto** (com JSON, o n8n pode quebrar arrays em vários itens; com texto, o payload chega inteiro). Retry ligado (3×) |
| 8 | **Postgres** – gravar bronze | `insert into bronze.api_respostas (fonte, endpoint, parametros, url, status_http, payload, lote_id) values ($1, $2, $3::jsonb, $4, 200, $5::jsonb, $6::uuid) on conflict (url, payload_hash) do nothing;` — usar **Query Parameters** (nunca concatenar JSON no SQL) |
| 9 | **Postgres** – silver | `select * from silver.fn_carregar_silver();` |
| 10 | **Postgres** – gold | `select * from gold.fn_carregar_gold();` |
| 11 | **Postgres** – fechar lote | `update bronze.log_execucao set finalizado_em = now(), status = 'sucesso', qtd_chamadas = ..., qtd_respostas_novas = ... where lote_id = ...;` |
| 12 | **Error Trigger** (workflow de erro) | Marca o lote como `erro` com a mensagem (e opcionalmente avisa por e-mail/Telegram) |

- Credencial: **uma única** credencial Postgres chamada **"Supabase Radar"**, apontando para o **pooler** do alvo da vez (host copiado do painel, porta 5432, usuário `postgres.<project_ref>`, SSL ligado). No dev, o teste rodou com **Ignore SSL Issues**; no oficial, só com o certificado (CA) do Supabase (`n8n/README.md` §2). Trocar dev → oficial = editar os campos dessa credencial; os nós não mudam (`docs/AMBIENTES.md` §3).
- Exportar como `n8n/radar_expansao_semanal.json` (o export **não leva senhas**, só a referência da credencial) e salvar o **print de uma execução verde** em `docs/img/n8n_execucao_ok.png`.
- **Hospedagem, decidida em 13/12:** a partir do D5, **n8n Cloud (trial)**, porque o agendamento de segunda, 06:30, não pode depender de um computador ligado. Até lá, o teste da T11 roda no **Docker local** (`n8n/docker-compose.yml`), gravando só no dev.
- **Plano B: o mesmo Docker**, se o Cloud ficar indisponível ou o trial acabar. O JSON do workflow é o mesmo; muda só onde ele roda, e a credencial é criada de novo. Nesse caso, o agendamento só roda com o computador e o Docker ligados. A imagem oficial do n8n não traz Python, então o workflow não chama o `src.pipeline`.

---

## 12. App Streamlit (`src/app/app.py`)

> Visual, componentes, gráficos e microcopy: **`docs/DESIGN_APP.md`** (tema "Radar Vitalis"). Navegação com `st.navigation`, layout `wide`.

| Página | Conteúdo | Pergunta |
|---|---|---|
| **Ranking** (início) | Cabeçalho com o semáforo do momento (leitura geral + 1 frase; em **Cautela**, dizer que a lista vale como prioridade para quando o momento virar); cartões: nº de elegíveis, #1 nacional, região com mais cidades no Top 50; filtros **Região**, **UF**, **faixa populacional**; tabela com posição, município, UF, nota final, as 5 notas (barras de progresso) e ⚠️ **−10%** quando houver **alerta de diluição**; gráfico de barras Top 10; **cartões do Top 5 recomendado** (`posicao_recomendada`), com destaque "abrir agora" nas primeiras `lojas_recomendadas_agora`, e a frase "por quê" automática (regra abaixo); cidade pulada leva *"mesma região de X, que já está na recomendação"* (cruzar por `regiao_imediata_id`, nunca pelo nome: Valença e Itabaiana são duas regiões cada) | P1, P2, P3, P4, P6, P8 |
| **Município** | Seleção de município; cartões população, densidade, renda das famílias, PIB, PIB per capita (e comparação com a média da UF), crescimento da população × crescimento real do PIB, % 60+; notas por critério × peso; posição nacional e na UF; motivo se inelegível | P5, P7, P8 |
| **Simulador de pesos** | Botões com os perfis Proximidade (oficial), Pesos iguais e Premium (lidos de `gold.metodologia_ranking`) + sliders livres + chave **"Aplicar penalidade de diluição"** (ligada por padrão, fator lido da metodologia); recalcula a nota **no app** a partir das 5 notas da gold (soma ponderada, pesos normalizados para 100%, × fator quando há alerta e a chave está ligada) e mostra quantas cidades entram/saem do Top 10 em relação ao oficial. O Top 5 recomendado é refeito com a mesma regra do §6.2, item 9 (`regiao_imediata_id` está na gold) | P8, P9 |
| **Cenário econômico** | Semáforo com os 4 sinais e o texto; linhas: Selic (fim do mês), dólar (média do mês), IPCA 12m geral × farma (com o spread) | P10–P13 |
| **Como calculamos** | Fator onde × fator quando; critérios, pesos, penalidade de diluição e justificativas (de `gold.metodologia_ranking`), filtros, fontes com códigos, datas de referência (ano da população, do PIB e da renda, `ano_renda`), nome da região do cliente (`valor_texto` do `filtro_regiao_cliente`), última atualização (`bronze.log_execucao` → expor via view gold se necessário), limitações (renda é média e de 2022; PIB atípico; densidade municipal; janelas do alerta de diluição), teste de robustez com e sem penalidade. Citações do Datacast **só** de `docs/negocio/datacast_citacoes.md` | Transparência |

**Frase "por quê"** (Top 5 e tela Município), montada no app a partir da gold:
- Os 2 critérios com maior nota, com o valor bruto em linguagem de negócio (ex.: *"cresce 2,1% ao ano (nota 96) e tem 1.850 hab./km² (nota 91)"*).
- Se houver alerta: *"⚠️ população +X% a.a. e economia +Y% a.a. real: a economia por habitante está encolhendo, nota −10%"*.
- Se houver `pib_atipico`: ℹ️ com a frase do `prd.md` §5.3.1, com o número de vezes lido de `valor_max` do item `aviso_pib_atipico`. Não muda a nota. Se for nulo, mostrar "sem dado", como no alerta.
- Sem jargão ("percentil", "CAGR") na frase; o detalhe fica em "Como calculamos" (princípio PN-12).

Regras do app:
- Lê **somente o schema gold**, com o usuário **`app_leitura`** (só `SELECT`).
- `@st.cache_data(ttl=3600)` nas consultas.
- Credenciais em `st.secrets` (`.streamlit/secrets.toml` local, **no `.gitignore`**; no Streamlit Cloud em *Settings → Secrets*), **uma seção por alvo** e a chave `alvo`:
  ```toml
  alvo = "dev"                      # no Streamlit Cloud: "oficial"
  [connections.dev]
  url = "postgresql://app_leitura.<ref_dev>:<senha>@<host_pooler_dev>:5432/postgres?sslmode=require"
  [connections.oficial]
  url = "postgresql://app_leitura.<ref_oficial>:<senha>@<host_pooler_oficial>:5432/postgres?sslmode=require"
  ```
  No app: `conn = st.connection(st.secrets.get("alvo", "oficial"), type="sql")`. O app mostra no rodapé qual alvo está lendo (só o nome `dev`/`oficial`, nunca host ou ref).
- O app **não importa** nada de `src/ingestao` nem de `src/transformacao` (fica autocontido para o deploy).

Permissões do usuário do app:
```sql
create role app_leitura login;   -- sem senha: definida à mão em cada projeto (docs/AMBIENTES.md §3, passo 4)
grant usage on schema gold to app_leitura;
grant select on all tables in schema gold to app_leitura;
alter default privileges in schema gold grant select on tables to app_leitura;
```
(No pooler do Supabase o usuário vira `app_leitura.<project_ref>`.)

---

## 13. Estrutura do repositório

```
radar-expansao/
├── README.md
├── prd.md
├── spec.md
├── agents.md
├── CLAUDE.md                     # Claude Code: importa agents.md
├── .claude/
│   ├── settings.json             # permissões e hooks; bloqueia leitura de .env e secrets
│   ├── settings.local.json       # só da máquina (RADAR_PYTHON); fora do Git
│   ├── agents/                   # revisores só leitura: analista-negocio-farma, revisor-dados-sql, designer-ux-dataviz
│   ├── commands/                 # /tarefa, /validar, /checar-aderencia, /registrar-prompt
│   └── hooks/                    # rodar.sh (acha o Python), proteger.py (PreToolUse), pos_edicao.py (PostToolUse: ruff)
├── .vscode/                      # settings.json + extensions.json (compartilhados)
├── prompts/                      # 1 arquivo por prompt relevante (NNN_etapa_assunto.md)
├── docs/                         # mapa "onde está cada contexto": agents.md §12
│   ├── DESAFIO_COMPLETO.md       # enunciado destrinchado, entregáveis, avaliação
│   ├── PLANO_EXECUCAO.md         # cronograma D1–D8, papéis, checklist de entrega, plano B
│   ├── KICKOFF_PROMPTS.md        # prompts 0 a 10, um por etapa
│   ├── PITCH_6_SLIDES.md         # roteiro da apresentação
│   ├── PROJETO_CLAUDE.md         # nome, descrição, conhecimento e instruções do Projeto no claude.ai
│   ├── REFERENCIA_APIS.md        # códigos e pegadinhas das APIs, testados
│   ├── AMBIENTES.md              # dev × oficial: variáveis, migrations, passo a passo da troca
│   ├── COMO_TRABALHAMOS.md       # SDD leve + harness, VS Code, trabalho em dupla
│   ├── TAREFAS.md                # backlog T01–T20 com spec, aceite e revisor
│   ├── DESIGN_APP.md             # direção de design do app
│   ├── negocio/                  # princípios PN-01..14, citações e transcrição revisada do Datacast, contexto do varejo farma
│   └── img/                      # prints do app, do n8n, diagrama
├── notebooks/
│   └── 01_exploracao_apis.ipynb  # Etapa 2, executado com as saídas salvas
├── src/
│   ├── __init__.py
│   ├── comum/                    # config.py (lê SUPABASE_ALVO e monta a URL), db.py, cli.py (erro sem traceback nem segredo), log.py, testar_conexao.py
│   ├── banco/
│   │   ├── migrar.py             # aplica migrations no alvo (--alvo, --status, --confirmar-oficial)
│   │   └── sql/
│   │       ├── migracoes/        # V001__schemas.sql … (versionadas, aplicadas 1 vez por banco)
│   │       └── repetiveis/       # R10__silver_views.sql … R90__permissoes_app.sql (reaplicadas se mudarem)
│   ├── ingestao/                 # requisicao.py (HTTP com tentativas), cliente_ibge.py, cliente_bcb.py, bronze.py, catalogo.py, backfill.py, incremental.py
│   ├── transformacao/
│   │   ├── executar.py
│   │   └── validacoes.py
│   ├── pipeline.py
│   └── app/
│       └── app.py
├── .streamlit/
│   └── config.toml               # tema (pode ir para o Git); secrets.toml NÃO (modelo em docs/AMBIENTES.md)
├── n8n/
│   └── radar_expansao_semanal.json
├── tests/                        # pytest das regras críticas e dos hooks (test_hooks.py)
├── requirements.txt
├── requirements-dev.txt          # ruff, pytest, ipykernel
├── pyproject.toml                # config do ruff e do pytest
├── .env.example
├── .gitattributes                # LF obrigatório em .sh e .sql
└── .gitignore
```

---

## 14. Como rodar

```bash
# 1. Ambiente
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # preencher os blocos DEV_ e/ou OFICIAL_; SUPABASE_ALVO=dev
python -m src.comum.testar_conexao   # mostra o alvo e a versão do Postgres

# 2. Migrations (idempotente; registra em meta.migracoes)
python -m src.banco.migrar --status
python -m src.banco.migrar

# 3. Carga inicial completa (bronze → silver → gold)
python -m src.pipeline --modo backfill
# no projeto oficial: acrescentar --alvo oficial --confirmar-oficial (docs/AMBIENTES.md §3)

# 4. Carga incremental (o mesmo que o n8n faz)
python -m src.pipeline --modo incremental

# 5. Checagens de qualidade
python -m src.transformacao.validacoes

# 6. App local
streamlit run src/app/app.py
```

---

## 15. Registro de decisões

| ID | Decisão | Alternativa descartada | Motivo |
|---|---|---|---|
| D-01 | Transformações em funções SQL no Postgres | Só Pandas em scripts | n8n roda tudo sem máquina com Python; mesma lógica para Python e n8n |
| D-02 | Lote IBGE = 1 período × `N6[all]`; 9514 por UF; fallback por UF | Pedir `all` | `all × N6[all]` → HTTP 500 (testado) |
| D-03 | Crescimento = CAGR Censo 2022 → estimativa mais recente | 2021 → 2026 | Estimativas até 2021 têm base no Censo 2010 (não comparáveis) |
| D-04 | PIB per capita com população do mesmo ano do PIB (média geométrica 2022–2024 para 2023) | PIB 2023 ÷ população 2026 | Evita misturar anos; quando o PIB 2024 sair, usa a estimativa 2024 direto |
| D-05 | Marca d'água = último período na silver | Data da última execução | Reflete o dado realmente carregado |
| D-06 | Bronze em tabela única com hash do payload | Uma tabela por endpoint | Simples, auditável, idempotente |
| D-07 | Notas por percentil entre elegíveis | Min-máx | Robusto a valores extremos de densidade, população e renda |
| D-08 | Macro fora da nota municipal; vira semáforo | Somar macro na nota | Macro é igual para todos os municípios: não diferencia cidades |
| D-09 | Histórico macro desde jan/2020 | Desde 2001 | A tabela 7060 do IPCA começa em 2020-01 |
| D-10 | App lê só gold com usuário somente leitura | `service_role` | Segurança: nenhuma chave poderosa no app |
| D-11 | Densidade = população atual ÷ área do Censo 2022 (IBGE 4714), com 15% de peso | Ignorar densidade | Datacast: farmácia popular vive de tração/volume de cupons; 4714 também traz a população do Censo (substitui a 4709) |
| D-12 | Alerta de diluição = crescimento da população > crescimento real do PIB (PIB 4 anos, deflacionado pelo IPCA da 7060) | Crescimento do PIB per capita 2019→2023 | A população de 2019 tem base no Censo 2010 (quebra metodológica); PIB nominal precisa de deflator |
| D-13 | 4º sinal do semáforo: margem farma (IPCA farma 12m − IPCA geral 12m) e leitura por pontuação | Só 3 sinais | Datacast: inflação esmaga a margem; o preço do remédio é regulado (CMED), então o spread mostra se o custo sobe mais que o preço |
| D-14 | Três perfis de peso (proximidade, pesos iguais, premium) + simulador no app | Um único conjunto de pesos | Datacast (07:48–08:13): "o algoritmo tem que ser calibrado de forma específica para cada cliente"; responde a provocação "muita gente com renda baixa é oportunidade ou armadilha?" |
| D-16 | **Dois alvos de banco** (`dev`, `oficial`) escolhidos só por variável de ambiente; migrations em `src/banco/sql/` (`V…` versionadas com checksum em `meta.migracoes`, `R…` repetíveis), todas idempotentes; escrita no oficial exige `--confirmar-oficial` | URL única no `.env`; usar o Supabase CLI (`supabase db push`) | O squad testa num projeto pessoal e entrega no projeto do grupo: a troca vira uma variável e um comando. O runner próprio não exige instalar o CLI nem vincular o projeto, e o controle por checksum impede editar migration já aplicada |
| D-15 | Alerta de diluição **também reduz a nota**: `nota_final = nota_base × 0,90` quando há alerta; fator em `gold.metodologia_ranking`, vale nos 3 perfis; `nota_base` e `posicao_sem_penalidade` guardadas | (a) Só mostrar o alerta; (b) excluir a cidade; (c) desconto proporcional à diferença entre os crescimentos | Decisão do squad (13/12). (a) deixaria o critério crescimento (30%) premiar a cidade que dilui renda, o erro da história do Datacast; (b) é duro demais para um indicador com janelas diferentes; (c) é mais difícil de explicar ao diretor e sensível a ruído. 10% fixo é simples, calibrável e auditável (Q14, Q15) |
| D-17 | **Poder de compra = renda domiciliar mensal por pessoa, média (Censo 2022, IBGE 10295 var 13431)**, no lugar do PIB per capita | (a) PIB per capita limitado no percentil 90; (b) valor adicionado sem indústria (5938 var 498 − 517); (c) excluir PIB per capita > 3× a mediana da UF; (d) a mediana da renda (var 13534) | T08. O PIB de petróleo e mineração não chega ao morador: Maricá tinha a 2ª maior nota de renda, e a renda das famílias dela é a 204ª entre 634. (a) deixa Maricá em 2º e é o plano B; (b) não corrige e só existe até 2021; (c) corte arbitrário que tira 43 cidades. Custo: com pesos iguais ficam 6 das 10, abaixo dos 7 do PRD §5.5; o app explica, e os pesos não mudam |
| D-18 | Aviso `pib_atipico` (PIB per capita > 3× a mediana da UF) na tela, **sem mudar a nota** | Desconto na nota; trocar o PIB do alerta por outro dado | O alerta de diluição depende do PIB e fica cego nessas cidades. Não há outro dado anual por município nas duas APIs |
| D-19 | Municípios da região do cliente fora (`regiao_atual_do_cliente`), com a lista da API de localidades e o nome da região em `gold.metodologia_ranking.valor_texto` | Lista fixa de 39 códigos no SQL | Rastreável até a bronze; para outro cliente, troca-se só o nome. Região inexistente para a carga, em vez de não excluir ninguém |
| D-20 | **Top 5 recomendado = no máximo 1 cidade por região imediata do IBGE**, em `posicao_recomendada`; nota e posição não mudam | Desconto na nota da vizinha; limite por estado; distância em km; tabela separada | Decisão do squad (13/12). Evita duas lojas disputando o mesmo cliente: Balneário Camboriú, Itajaí e Itapema são da mesma região. A nota mede a cidade, e vizinha melhor não a piora. Distância exigiria coordenadas, fora das duas APIs. Coluna no ranking em vez de tabela: uma fonte só |
| D-21 | **Ritmo de abertura** em `momento_expansao.lojas_recomendadas_agora`: Favorável 5, Neutro 2, Cautela no máximo 1 | Só o texto da leitura; mudar a lista conforme o semáforo | Decisão do squad (13/12). O diretor precisa de um número, não só de "abrir as melhores". A lista não muda, porque macro não diferencia cidades (D-08) |
| D-22 | **Favorável só libera as 5 lojas no 2º mês seguido**, comparando com `leitura_mes_anterior`, calculada na própria carga; Cautela vale na hora | Guardar o histórico das leituras numa tabela; exigir 2 meses também para Cautela | Decisão do squad (13/12, PRD §5.6). Loja aberta cedo custa caro para desfazer; esperar um mês custa pouco. Recalcular dispensa histórico e funciona desde a 1ª carga. Custo: se o IBGE revisar o mês passado, a leitura anterior muda junto |
| D-23 | **O ritmo é o total do plano 2027**, contando as lojas já abertas, nas três leituras | Número de lojas a mais; guardar quantas já abriram | Decisão do squad (13/12, PRD §5.6). "Abrir 2" repetido a cada mês viraria 4. O banco não guarda as aberturas, que não vêm do IBGE nem do BCB: o texto avisa e o diretor desconta |
