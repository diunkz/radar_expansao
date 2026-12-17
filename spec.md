# spec.md · Como construir, etapa por etapa

> Execute **uma etapa por vez**, só quando pedido. Estado, regras de negócio (R1–R10) e decisões estão no **CONTEXTO.md**. Critérios e pesos vêm do **prd.md**.

## Arquitetura

```
API IBGE ──┐                                                               ┌─► Streamlit
           ├─► bronze.api_responses ──► silver (estrela) ──► gold ─────────┘
API BCB  ──┘        (cru, jsonb)        silver.atualizar()   gold.atualizar()

Carga inicial: scripts Python (requests)
Carga semanal: n8n local executando os mesmos scripts Python
```

As regras de transformação vivem **só no banco**, em funções SQL. O Python busca os dados e registra na bronze; o n8n apenas agenda e executa os scripts.

## Stack

| item | escolha |
|---|---|
| Linguagem | Python 3.12 |
| Ambiente | UV (`.venv`, `pyproject.toml`, `uv.lock`) e `requirements.txt` exportado |
| Bibliotecas | `requests`, `psycopg[binary]`, `python-dotenv`, `streamlit` |
| Desenvolvimento | `pytest`, `ruff` |
| Banco | PostgreSQL no Supabase |
| Acesso da IA ao banco | MCP do Supabase, só no desenvolvimento |
| Transformações | SQL puro |
| Automação | n8n local, instalado com Node |
| Dashboard | Streamlit Cloud |

## Como rodar

```bash
uv sync
cp .env.example .env    # preencher DATABASE_URL
uv run python src/transformacao/aplicar_sql.py sql/00_bronze.sql
uv run python src/transformacao/aplicar_sql.py sql/01_silver.sql
uv run python src/transformacao/aplicar_sql.py sql/02_gold.sql
uv run python src/transformacao/aplicar_sql.py sql/03_acesso.sql
uv run python src/ingestao/ingerir.py
uv run python src/transformacao/aplicar_sql.py --query "select silver.atualizar(); select gold.atualizar();"
uv run pytest
uv run streamlit run src/app/app.py
```

Antes de abrir o dashboard, definir a senha do usuário `radar_leitura` no SQL Editor do Supabase e gravar a conexão desse usuário em `.streamlit/secrets.toml`, fora do Git (passo a passo no `README.md`).

`requirements.txt` é gerado, nunca editado à mão:

```bash
uv export --format requirements-txt --no-hashes --no-dev -o requirements.txt
```

---

## Conexão com o Supabase

| quem | como conecta |
|---|---|
| Scripts Python, n8n (por meio dos scripts) e Streamlit | `DATABASE_URL` (Session pooler) |
| IA, durante o desenvolvimento | MCP do Supabase |

- O pipeline e o dashboard **não dependem do MCP**: rodam sem a IA, inclusive na máquina do avaliador.
- Todo SQL de estrutura ou de regra é salvo em `sql/` **antes** de ser aplicado pelo MCP, e o arquivo é o que vale.
- O MCP é configurado restrito a este projeto do Supabase; tokens não vão para o repositório.

---

## Fontes, endpoints e parâmetros (testados em 13/12/2026)

### IBGE
Base: `https://servicodados.ibge.gov.br`. Respostas compactadas (gzip), tratadas automaticamente pelo `requests`.

| dado | caminho | períodos disponíveis |
|---|---|---|
| Regiões (5) | `/api/v1/localidades/regioes` | — |
| Estados (27) | `/api/v1/localidades/estados` | — |
| Municípios (5.571) | `/api/v1/localidades/municipios` | — |
| População (pessoas) | `/api/v3/agregados/6579/periodos/{ano}/variaveis/9324?localidades=N6[all]` | 2001–2006, 2008, 2009, 2011–2021, 2024–2026 |
| PIB (mil reais) | `/api/v3/agregados/5938/periodos/{ano}/variaveis/37?localidades=N6[all]` | 2002–2023 |
| IPCA (%) | `/api/v3/agregados/7060/periodos/{aaaamm}-{aaaamm}/variaveis/63\|2265?localidades=N1[all]&classificacao=315[7169]` | 202001–202611 |
| Períodos de um agregado | `/api/v3/agregados/{agregado}/periodos` | — |

- Variável `63` = variação mensal; `2265` = acumulada em 12 meses; `315[7169]` = índice geral.
- Formato dos agregados: lista (uma por variável) → `resultados[].series[]` → `localidade.id` e `serie` (`{"periodo": "valor"}`). Valores chegam como texto.

### Banco Central (SGS)
`https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

| série | código | frequência | unidade |
|---|---|---|---|
| Meta da Selic | `432` | diária (inclui fins de semana) | % ao ano |
| Dólar (compra) | `10813` | dias úteis | R$ por US$ |

- Formato: `[{"data": "02/01/2023", "valor": "5.3430"}]`.
- Datas obrigatórias; no máximo **10 anos** por chamada.
- A série 432 traz **datas futuras** (vigência da meta). Sempre enviar `dataFinal` = hoje.
- A API pode responder HTML no lugar de JSON (inclusive HTTP 503 após chamadas seguidas).

### Limite do IBGE e divisão das chamadas
Pedir todos os anos para todos os municípios devolve **HTTP 500**. Um ano por chamada funciona (cerca de 90 KB, menos de 2 s).

| fonte | lote |
|---|---|
| População e PIB | 1 ano por chamada, todos os municípios |
| IPCA | 1 chamada com o intervalo de meses |
| BCB | janelas de até 10 anos por série |

### Carga inicial
- População: 2021, 2024, 2025, 2026.
- PIB: 2021, 2022, 2023.
- IPCA, Selic e dólar: desde janeiro/2020.

### Carga de dados novos
| fonte | como descobrir o que é novo |
|---|---|
| População e PIB | consultar `/periodos` e buscar só anos maiores que o último salvo |
| IPCA | consultar `/periodos` e buscar só meses maiores que o último salvo |
| Selic e dólar | `dataInicial` = última data salva (inclusive, para a janela nunca ficar vazia) e `dataFinal` = hoje |
| Localidades | recarregar a cada execução; a bronze ignora resposta idêntica |

Revisões de anos já carregados não são buscadas automaticamente.

---

## Modelo de dados

### Bronze
**`bronze.api_responses`**

| coluna | tipo | descrição |
|---|---|---|
| `id` | `bigint identity` PK | chave técnica |
| `source` | `text not null` | `ibge` ou `bcb` |
| `endpoint` | `text not null` | URL sem os parâmetros |
| `parameters` | `jsonb not null` | parâmetros da chamada (incluindo os do caminho) |
| `payload` | `jsonb` | resposta original; nula em caso de erro |
| `payload_hash` | `text` gerada (`md5(payload::text)`) | comparação de respostas |
| `ingested_at` | `timestamptz not null default now()` | data e hora da ingestão |
| `execution_id` | `text not null` | identificador da execução |
| `status` | `text not null` | `sucesso` ou `erro` |
| `error_message` | `text` | erro, sem credenciais |

Função `bronze.registrar(...)`: único ponto de gravação. Não insere se o hash for igual ao da **última** resposta de sucesso com o mesmo `source`, `endpoint` e `parameters`. Nunca atualiza nem apaga.

Função `bronze.ultimos_periodos()`: último período salvo por indicador, usada pela carga incremental.

### Silver (modelo estrela)

| tabela | colunas (tipo) | chaves |
|---|---|---|
| `silver.dim_regiao` | `regiao_id int`, `sigla text`, `nome text` | PK `regiao_id` |
| `silver.dim_estado` | `estado_id int`, `sigla text`, `nome text`, `regiao_id int` | PK `estado_id`; FK região |
| `silver.dim_municipio` | `municipio_id int`, `nome text`, `estado_id int` | PK `municipio_id`; FK estado |
| `silver.dim_calendario` | `data date`, `ano int`, `trimestre int`, `mes int` | PK `data` |
| `silver.fato_indicador_municipal` | `municipio_id int`, `indicador text`, `data date`, `valor numeric`, `unidade text`, `bronze_id bigint` | PK (`municipio_id`, `indicador`, `data`); FK município, calendário, bronze |
| `silver.fato_indicador_macro` | `indicador text`, `data date`, `valor numeric`, `unidade text`, `bronze_id bigint` | PK (`indicador`, `data`); FK calendário, bronze |

| `indicador` | `unidade` | `data` |
|---|---|---|
| `populacao` | `pessoas` | 1º de janeiro do ano |
| `pib` | `mil_reais` | 1º de janeiro do ano |
| `ipca_mensal` | `percentual` | 1º dia do mês |
| `ipca_12m` | `percentual` | 1º dia do mês |
| `selic_meta` | `percentual_ao_ano` | dia |
| `cambio_usd` | `brl_por_usd` | dia |

### Gold

**`gold.indicadores_municipio`** (1 linha por município) — perguntas 3 e 4

`municipio_id`, `municipio`, `estado_sigla`, `estado`, `regiao` · `populacao`, `ano_populacao` · `pib_mil_reais`, `ano_pib` · `pib_per_capita`, `ano_populacao_pib` · `pib_per_capita_uf`, `acima_media_uf boolean` · `populacao_inicial`, `ano_inicial`, `crescimento_pct` · `elegivel boolean`, `motivo_exclusao` · `atualizado_em`

**`gold.ranking_expansao`** (1 linha por município elegível) — perguntas 1 e 2

`posicao`, `municipio_id`, `municipio`, `estado_sigla`, `regiao` · `populacao`, `pib_per_capita`, `crescimento_pct` · `nota_populacao`, `nota_pib_per_capita`, `nota_crescimento` · `peso_populacao`, `peso_pib_per_capita`, `peso_crescimento` · `nota_final` · `ano_populacao`, `ano_pib`, `ano_populacao_pib`, `ano_inicial` · `versao_formula`, `calculado_em`

**`gold.contexto_macro`** (1 linha por mês e indicador) — perguntas 5 a 8

`mes date`, `indicador`, `valor numeric`, `unidade`, `regra_agregacao`, `mes_parcial boolean`, `variacao_12m numeric`, `sinal text`, `recomendacao text`, `origem`, `atualizado_em`

---

## Regras de transformação

### Bronze → Silver (`silver.atualizar()`)
- **S1** Usar só registros com `status = 'sucesso'`.
- **S2** Achatar o JSON do IBGE: uma linha por localidade + período + valor.
- **S3** `"-"`, `"..."` e qualquer texto não numérico viram `NULL`.
- **S4** Converter datas (`dd/MM/aaaa`, `aaaa`, `aaaamm`) para `date` e valores para `numeric`.
- **S5** Códigos oficiais do IBGE como inteiros. Estado e região do município vêm de `regiao-imediata.regiao-intermediaria.UF` (há município sem `microrregiao`).
- **S6** Duplicatas: vence o maior `ingested_at`, depois o maior `id`.
- **S7** Ignorar datas posteriores a hoje.
- **S8** Reconstruir toda a silver a partir da bronze, em uma única transação.

### Silver → Gold (`gold.atualizar()`)
- **G1** `ano_populacao` = último ano de população. `ano_inicial` = último ano disponível até `ano_populacao - 2`.
- **G2** `ano_pib` = último ano de PIB. `ano_populacao_pib` = o mesmo ano, se houver população; senão, o ano disponível mais próximo (empate: o mais recente). Hoje: PIB 2023 ÷ população 2024.
- **G3** `pib_per_capita = pib_mil_reais × 1000 / população de ano_populacao_pib`.
- **G4** `pib_per_capita_uf` = soma do PIB do estado × 1000 / soma da população do estado, nos mesmos anos, considerando municípios com os dois valores.
- **G5** `crescimento_pct = (populacao / populacao_inicial - 1) × 100`.
- **G6** Elegível: população entre 50.000 e 500.000 (inclusive) e os três critérios não nulos. Os demais recebem `motivo_exclusao`.
- **G7** Nota de cada critério = `percent_rank() × 100` entre os elegíveis, em ordem crescente.
- **G8** `nota_final` com pesos 0,40 (crescimento), 0,30 (PIB per capita), 0,30 (população). `versao_formula = 'v1'`.
- **G9** Posição por `nota_final` desc, `populacao` desc, `municipio_id` asc.
- **G10** `contexto_macro` mensal: Selic = último valor do mês até hoje; dólar = média dos dias úteis; IPCA = valor do mês.
- **G11** `variacao_12m` = valor do mês menos o do mesmo mês 12 meses antes (dólar em %). `sinal` = `favoravel` (queda), `desfavoravel` (alta) ou `estavel`, para `selic_meta`, `ipca_12m` e `cambio_usd`.
- **G12** `recomendacao` por mês completo: `expandir agora` se 2 ou 3 sinais forem favoráveis; senão, `esperar`.

---

## Etapa 0 · Ambiente e banco
**Entrega:** `pyproject.toml`, `uv.lock`, `requirements.txt`, `.gitignore`, `.env.example`, `src/transformacao/aplicar_sql.py`

Requisitos
- `.gitignore` inclui `.env`, `.venv/`, `__pycache__/`, `.DS_Store` e `.streamlit/secrets.toml`.
- `.env.example` tem só o nome `DATABASE_URL`, sem valor.
- `aplicar_sql.py`: `arquivo.sql` executa o arquivo; `--query "..."` imprime o resultado.
- Os scripts leem e gravam arquivos sempre em UTF-8 (`encoding="utf-8"`).

Critérios de aceite
- `uv sync` termina sem erro.
- `aplicar_sql.py --query "select 1"` responde a partir do Supabase.
- `git status` não mostra `.env` nem `.venv/`.

---

## Etapa 1 · Ingestão → Bronze
**Entrega:** `sql/00_bronze.sql`, `src/ingestao/ingerir.py`

Requisitos
- Criar os schemas `bronze`, `silver` e `gold`, a tabela e as funções da bronze.
- `requests` com timeout de 60 s, `try/except` e até 3 tentativas com espera crescente.
- HTTP diferente de 200 ou corpo que não é JSON = erro, registrado com `status = 'erro'`.
- Payload gravado como veio, sem transformação.
- Parâmetros `--fonte ibge|bcb|todas`, `--modo inicial|incremental` e `--execucao-id`.
- O modo `incremental` segue a tabela "Carga de dados novos".
- `DATABASE_URL` usa o **Session pooler** do Supabase (IPv4), com SSL.
- O script termina com código diferente de zero se alguma chamada falhar.

Critérios de aceite
- A carga inicial grava todas as fontes, sem linhas com `status = 'erro'` pendentes de nova tentativa.
- Cada linha tem fonte, endpoint, parâmetros, data/hora e payload.
- Rodar 2 vezes seguidas não aumenta `count(*)` (salvo dado novo na API).
- Uma chamada forçada a falhar fica registrada como erro e o script sai com código diferente de zero.

---

## Etapa 2 · Silver
**Entrega:** `sql/01_silver.sql` (tabelas e `silver.atualizar()`), testes em `tests/`

Requisitos
- Aplicar S1 a S8, com o comentário `-- S<n>` em cada trecho que aplica a regra.

Critérios de aceite
- `dim_regiao` = 5, `dim_estado` = 27, `dim_municipio` = 5.571.
- Boa Esperança do Norte (5101837) tem população 2024 nula, não zero.
- Nenhuma data futura nos fatos.
- Uma amostra de 5 valores bate com o payload da bronze.
- Rodar `silver.atualizar()` 2 vezes dá as mesmas contagens.

---

## Etapa 3 · Gold
**Entrega:** `sql/02_gold.sql` (tabelas, `gold.atualizar()` e `gold.validar()`), testes em `tests/`

Requisitos
- Aplicar G1 a G12, com `-- G<n>`.
- `gold.validar()` lança erro se alguma verificação abaixo falhar.

Critérios de aceite
- `indicadores_municipio` tem uma linha por município.
- `ranking_expansao` só tem municípios entre 50 e 500 mil habitantes (cerca de 638).
- `nota_final` é recalculável a partir das três notas e pesos.
- Posições sem repetição; notas entre 0 e 100.
- `contexto_macro` tem os quatro indicadores, um valor por mês.

---

## Etapa 4 · Automação com n8n local
**Entrega:** `n8n/radar_expansao.json` e `n8n/execucao_sucesso.png`

Requisitos
- n8n instalado localmente com Node (Mac ou Windows).
- `N8N_LISTEN_ADDRESS=127.0.0.1`: o n8n só aceita acesso deste computador.
- Liberar o nó **Execute Command** (desativado por padrão nas versões 2.x) com `NODES_EXCLUDE="[]"`.
- Iniciar o n8n **a partir da pasta do projeto**, para os comandos usarem caminhos relativos; o workflow não tem caminho pessoal.
- Gatilho: toda segunda-feira às 06:00 (America/Sao_Paulo). O computador precisa estar ligado e o n8n aberto.
- Nós Execute Command, em ordem, com comandos iguais no Mac e no Windows:
  1. `uv run python src/ingestao/ingerir.py --modo incremental --execucao-id {{ $execution.id }}`
  2. `uv run python src/transformacao/aplicar_sql.py --query "select silver.atualizar()"`
  3. `uv run python src/transformacao/aplicar_sql.py --query "select gold.atualizar()"`
  4. `uv run python src/transformacao/aplicar_sql.py --query "select gold.validar()"`
- Comando com código diferente de zero interrompe o fluxo, e a execução termina como erro.
- A credencial do banco vem do `.env`; nenhuma regra de transformação dentro do workflow.
- Exportar pelo menu **⋯ → Download**.

Como iniciar o n8n, na pasta do projeto (vai também no README):

```bash
# Mac e Linux
N8N_LISTEN_ADDRESS=127.0.0.1 NODES_EXCLUDE="[]" n8n start
```

```powershell
# Windows (PowerShell)
$env:N8N_LISTEN_ADDRESS="127.0.0.1"; $env:NODES_EXCLUDE="[]"; n8n start
```

Critérios de aceite
- Uma execução completa termina com sucesso (print salvo).
- Ao menos uma execução disparada pelo agendamento, sem clique manual.
- Uma falha forçada termina como erro.
- Uma segunda execução seguida não duplica dados.
- O JSON exportado não tem senha, token, string de conexão nem caminho pessoal.

---

## Etapa 5 · Dashboard Streamlit
**Entrega:** `src/app/app.py`, `sql/03_acesso.sql`, app publicado no Streamlit Cloud

Requisitos
- Ler **somente** a gold, com um usuário do banco só de leitura (`sql/03_acesso.sql`).
- Primeira tela: os 5 municípios recomendados, a posição "expandir agora ou esperar" e o porquê.
- Ranking com filtros por região e estado.
- Indicadores de cada município: população, PIB, PIB per capita e crescimento.
- Lista de cidades médias com PIB per capita acima do estado e maiores crescimentos.
- Selic, dólar e IPCA ao longo do tempo, com sinais.
- Explicação simples do cálculo, pesos, anos de referência, data de atualização e limitações do prd.md.
- O app não recalcula nota, posição, sinal nem recomendação.
- Mostrar a `recomendacao` do último mês completo.
- Credencial em `st.secrets` no Streamlit Cloud.

Critérios de aceite
- As 8 perguntas do prd.md são respondidas na tela.
- Os filtros funcionam.
- O link público abre sem login.

---

## Etapa 6 · GitHub, README e apresentação
**Entrega:** `README.md`, `prompts/` completa, apresentação de até 6 slides

README com: o problema, o cliente escolhido, a arquitetura, prints do Streamlit, link do app publicado, como rodar o projeto (Mac e Windows, com o próprio banco no Supabase e `.env`; declarar em quais sistemas foi testado), print do n8n e a seção **"Como eu usei IA neste projeto"**.

Slides: (1) cliente e problema; (2) como o Radar resolve; (3) arquitetura; (4) ranking final e recomendação; (5) como a IA foi usada; (6) próximos passos.

Critérios de aceite
- Em um clone limpo, as instruções do README funcionam.
- `requirements.txt` corresponde ao `uv.lock`.
- O histórico tem commits frequentes e descritivos.
- Nenhuma credencial no repositório ou no histórico.
- Os entregáveis do prd.md estão presentes.
