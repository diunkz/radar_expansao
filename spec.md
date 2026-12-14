# Especificação Técnica — Radar de Expansão

## 1. Arquitetura do Lakehouse

```mermaid
flowchart LR
    subgraph Fontes["APIs Públicas"]
        IBGE["API IBGE\n(Localidades + Agregados)"]
        BCB["API Banco Central\n(SGS: Selic e Dólar)"]
    end

    subgraph Orquestracao["Automação"]
        N8N["n8n\n(Schedule Semanal + Check Incremental)"]
    end

    subgraph Supabase["Lakehouse - Supabase (PostgreSQL)"]
        direction LR
        B["Schema: bronze\n(JSONB bruto + metadados)"]
        S["Schema: silver\n(Modelo Estrela: Dimensões e Fatos)"]
        G["Schema: gold\n(Tabelas analíticas e Ranking)"]
        B --> S --> G
    end

    subgraph Consumo["Apresentação"]
        ST["Streamlit Cloud\n(Dashboard Executivo)"]
    end

    N8N -->|Aciona scripts Python| IBGE
    N8N -->|Aciona scripts Python| BCB
    IBGE -->|requests em lotes| B
    BCB -->|requests janelas <= 10 anos| B
    G -->|psycopg2 / SQLAlchemy| ST
```

## 2. Fontes de Dados e Endpoints

### 2.1 API do IBGE (`https://servicodados.ibge.gov.br`)
| Dado | Endpoint | Parâmetros / Observações |
| :--- | :--- | :--- |
| Regiões | `/api/v1/localidades/regioes` | Carga completa (5 registros) |
| Estados (UF) | `/api/v1/localidades/estados` | Carga completa (27 registros) |
| Municípios | `/api/v1/localidades/municipios` | Carga completa (5.570 registros) |
| População Estimada | `/api/v3/agregados/6579/periodos/{ano}/variaveis/9324?localidades=N6[N3[{uf_id}]]` | Consultar `/periodos` antes; dividir por `ano` + `uf_id` |
| PIB Municipal (mil R$) | `/api/v3/agregados/5938/periodos/{ano}/variaveis/37?localidades=N6[N3[{uf_id}]]` | Consultar `/periodos` antes; dividir por `ano` + `uf_id` |
| IPCA Mensal (% var.) | `/api/v3/agregados/7060/periodos/{yyyymm}/variaveis/63?localidades=N1[all]` | Nível Brasil (`N1[all]`); períodos mensais |

### 2.2 API do Banco Central (`https://api.bcb.gov.br`)
Padrão: `/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

| Dado | Código SGS | Granularidade | Observação |
| :--- | :---: | :--- | :--- |
| Meta Selic (% a.a.) | `432` | Diária | Intervalo máximo de 10 anos por chamada |
| Dólar Comercial (Venda - R$) | `10813` | Diária | Intervalo máximo de 10 anos por chamada |

## 3. Estratégia de Lotes e Resiliência (IBGE e BCB)
- **IBGE (População e PIB):** Nunca consultar todos os anos e todos os municípios juntos. O script de ingestão consulta primeiro os períodos disponíveis (`/periodos`), itera sobre **1 ano por vez × 1 UF por vez** (`N6[N3[{uf_id}]]`), com `timeout=30`, `retry` exponencial (até 3 tentativas) e pausa curta (`0.3s`) entre requisições.
- **BCB (Selic e Dólar):** As chamadas são fatiadas em janelas de no máximo **5 anos** (bem abaixo do limite de 10 anos da API) para evitar timeouts.
- **Tratamento de Erros:** Erros HTTP ou de rede são capturados via `try/except`, registrados em log com endpoint/parâmetros e não interrompem silenciosamente o lote sem registro.

## 4. Modelagem de Dados (Supabase / PostgreSQL)

### 4.1 Camada `bronze` (Dado Bruto)
Tabela única particionável logicamente por `fonte` e `entidade`, preservando o JSON exato da API:

- `bronze.raw_api_responses`
  - `id` (`BIGSERIAL PK`)
  - `fonte` (`VARCHAR(20) NOT NULL`) — `'IBGE'` ou `'BCB'`
  - `entidade` (`VARCHAR(50) NOT NULL`) — ex.: `'populacao'`, `'pib'`, `'ipca'`, `'selic'`, `'dolar'`, `'municipios'`
  - `endpoint` (`TEXT NOT NULL`)
  - `parametros` (`JSONB`) — ex.: `{"ano": 2024, "uf_id": 31}`
  - `payload` (`JSONB NOT NULL`) — resposta original intacta
  - `ingested_at` (`TIMESTAMPTZ DEFAULT NOW()`)

### 4.2 Camada `silver` (Modelo Estrela)
**Dimensões:**
- `silver.dim_regiao` (`id_regiao INT PK`, `sigla VARCHAR(5)`, `nome VARCHAR(50)`)
- `silver.dim_estado` (`id_estado INT PK`, `sigla CHAR(2)`, `nome VARCHAR(50)`, `id_regiao INT FK`)
- `silver.dim_municipio` (`id_municipio INT PK`, `nome VARCHAR(100)`, `id_estado INT FK`)
- `silver.dim_calendario` (`data DATE PK`, `ano INT`, `mes INT`, `trimestre INT`, `ano_mes VARCHAR(7)`)

**Fatos:**
- `silver.fato_indicadores_municipais`
  - `id_municipio INT FK`, `ano INT`, `populacao BIGINT`, `pib_mil_reais NUMERIC(18,2)`, `updated_at TIMESTAMPTZ`
  - `PRIMARY KEY (id_municipio, ano)`
- `silver.fato_indicadores_macro`
  - `data DATE FK`, `indicador VARCHAR(20)` (`'SELIC'`, `'DOLAR'`, `'IPCA'`), `valor NUMERIC(12,4)`, `updated_at TIMESTAMPTZ`
  - `PRIMARY KEY (data, indicador)`

### 4.3 Camada `gold` (Pronta para Consumo)
- `gold.indicadores_municipio`: 1 linha por município com `id_municipio`, `municipio`, `uf`, `regiao`, `ano_populacao`, `populacao_atual`, `crescimento_pop_pct`, `ano_pib`, `pib_total_reais`, `pib_per_capita`.
- `gold.ranking_expansao`: 1 linha por município com `posicao_nacional`, `posicao_uf`, `id_municipio`, `municipio`, `uf`, `regiao`, `faixa_populacional`, `nota_faixa_pop`, `nota_crescimento`, `nota_pib_per_capita`, `nota_pib_total`, `score_expansao` (0–100) e `classificacao` (`'Alta Prioridade'`, `'Média Prioridade'`, `'Monitorar'`).
- `gold.contexto_macro`: agregação mensal (`ano_mes`, `selic_media_pct`, `dolar_medio_brl`, `ipca_mensal_pct`, `ipca_acumulado_12m_pct`).

## 5. Regras de Transformação
- **Bronze → Silver:**
  - Achatamento (*flatten*) da estrutura aninhada `resultados[].series[].serie` do IBGE.
  - Valores ausentes (`"-"`, `"..."`, `""`, `"X"`) convertidos para `NULL`.
  - Conversão de strings numéricas para `BIGINT` / `NUMERIC` e datas `dd/MM/yyyy` (BCB) e `yyyyMM` (IPCA) para `DATE`.
  - Deduplicação via `INSERT ... ON CONFLICT DO UPDATE` (idempotência).
- **Silver → Gold:**
  - `pib_per_capita = (pib_mil_reais * 1000) / populacao` usando o **mesmo ano de referência** do último PIB disponível.
  - `crescimento_pop_pct`: variação percentual entre o ano mais recente e o ano-base (ex.: últimos 5 anos disponíveis).
  - Normalização de notas (0–100) e aplicação dos pesos definidos no `prd.md` (30% faixa populacional, 30% crescimento, 25% PIB per capita, 15% PIB total).

## 6. Orquestração e Carga Incremental (n8n)
Abordagem mais robusta: **n8n como orquestrador + Python como motor de dados**.
1. **Trigger:** `Schedule Trigger` toda segunda-feira às 06:00 (BRT).
2. **Check Incremental (Nó Postgres / Supabase):** Consulta o último `ano` salvo em `silver.fato_indicadores_municipais` e a última `data` em `silver.fato_indicadores_macro`.
3. **Execução do Pipeline:** O n8n aciona os scripts Python (`ingestao` → `transformacao`) passando os parâmetros incrementais (via `Execute Command` em ambiente Docker/local ou via `HTTP Request` para endpoint de execução).
4. **Validação:** Nó Postgres verifica contagem de linhas na `gold.ranking_expansao` (deve ser 5.570) e registra sucesso/falha.

## 7. Stack e Execução Local
- **Linguagem:** Python 3.11+ (`requests`, `pandas`, `sqlalchemy`, `psycopg2-binary`, `python-dotenv`, `streamlit`, `plotly`)
- **Banco de Dados:** Supabase (PostgreSQL)
- **Automação:** n8n (workflow exportado em `n8n/radar_expansao_workflow.json`)
- **Deploy Dashboard:** Streamlit Cloud

```bash
# 1. Clonar e criar ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Configurar variáveis de ambiente
cp .env.example .env  # preencher DATABASE_URL do Supabase

# 3. Executar pipeline
python src/ingestao/run_bronze.py
python src/transformacao/run_silver.py
python src/transformacao/run_gold.py

# 4. Rodar dashboard
streamlit run src/app/app.py
```