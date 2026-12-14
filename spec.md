# SPEC — Arquitetura técnica | Radar de Expansão

**Versão:** 1.3 (proposta para implementação)  
**Data:** 14/12/2026  
**Referência:** [`prd.md`](prd.md)  
**Recorte:** São Paulo (IBGE UF 35), rede de farmácias

## 1. Arquitetura

```mermaid
flowchart LR
  I[IBGE: Localidades e Agregados] --> P[Python / requests]
  B[BCB: SGS] --> P
  P --> BR[(Supabase PostgreSQL\nbronze: JSONB imutável)]
  BR --> S[(silver: dimensões e fatos)]
  S --> G[(gold: indicadores, ranking e macro)]
  G --> ST[Streamlit Cloud]
  N[n8n / agendamento] --> A[GitHub Actions / pipeline Python]
  A --> P
```

A arquitetura usa **camadas lógicas de Lakehouse dentro de um PostgreSQL**; não pressupõe storage de objetos nem infraestrutura paga. Bronze é persistente e auditável; não aplicar a exclusão da Bronze usada no projeto anterior. `bronze.controle_execucao` registra cada disparo e se liga a `bronze.api_respostas` por `run_id`. A Gold é recalculada após a Silver, quando acionada a condição objetiva do §5, em uma única transação, para evitar publicação parcial do ranking.

## 2. Stack

- Python 3.11+; `requests`, `pandas`, `psycopg2-binary`, `python-dotenv`;
- PostgreSQL gerenciado no Supabase, schemas `bronze`, `silver`, `gold`;
- SQL para modelagem e agregações; Streamlit + Plotly para visualização;
- n8n para agendamento, GitHub Actions para executar scripts Python em ambiente acessível à nuvem;
- Git/GitHub para colaboração; `.env` local, GitHub Secrets e credenciais n8n para segredos.
- **Fonte única de parâmetros:** `config/parametros.py` para pesos, faixa de população, `LIMIAR_VA_INDUSTRIA`, janela macro, `TAMANHO_LOTE_IBGE`, `TIMEOUT_REQUISICAO_S`, `MAX_TENTATIVAS`, `JANELA_RECAPTURA` e `FORCAR_RECALCULO`; pesos base definidos apenas no PRD, e na Gold registrados como metadados da execução.

## 3. APIs, endpoints e parâmetros

> **Etapa 1: planejamento.** Os códigos informados vieram do briefing. Metadados, limites efetivos, variáveis adicionais, unidades e períodos devem ser testados na Etapa 2. Exceções marcadas com ✅: testado em 13/12/2026 na branch `feat/radar-v1.2` (`docs/REFERENCIA_APIS.md`, commit `c74afb5`); nesta linha, valem como contrato e serão repetidas como teste de fumaça na Etapa 2.

| Recurso | Método e endpoint planejado | Parâmetros/uso |
|---|---|---|
| Municípios paulistas | `GET https://servicodados.ibge.gov.br/api/v1/localidades/estados/35/municipios` | Códigos e nomes municipais, vínculos geográficos |
| Regiões / UFs | `GET https://servicodados.ibge.gov.br/api/v1/localidades/regioes` e `/api/v1/localidades/estados` | Dimensões de regiões e estados |
| Regiões intermediárias / imediatas | API Localidades do IBGE — rota e vínculo **[A CONFIRMAR — Etapa 2]** | Popular `silver.dim_regiao_intermediaria`, `silver.dim_regiao_imediata` |
| Períodos de estimativa populacional | `GET https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos` | Encontrar estimativa válida mais recente **posterior a 2022** |
| Estimativa de população | `GET https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/{ano}/variaveis/9324` | `localidades=N6[lista_de_codigos_ibge]`; parâmetro a testar |
| Censo 2022 municipal ✅ | `GET https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93\|6318\|614` | `localidades=N6[all]`; **1 chamada** (≈ 2 MB, ≈ 14 s, testada). Variável **93** = população residente (pessoas), usada em `populacao_censo_2022`; 6318 (área, km²) e 614 (densidade) vêm na mesma resposta e ficam só na Bronze. Recorte UF 35 na Silver |
| Períodos de PIB/VA | `GET https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos` | Descobrir último período válido publicado |
| PIB municipal | `GET https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/{ano}/variaveis/37` | PIB total; `localidades=N6[lista_de_codigos_ibge]`, unidade conforme briefing |
| VA total / indústria / serviços | `GET https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/{ano}/variaveis/{variavel_va}` | IDs, disponibilidade e unidades **[A CONFIRMAR — Etapa 2]** |
| Períodos de IPCA | `GET https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos` | Selecionar meses fechados da janela macro |
| IPCA Brasil — mensal | `GET https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/{AAAAMM}/variaveis/63` | `localidades=N1[all]`; verificar resposta |
| IPCA Brasil — 12 meses | `GET https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/{AAAAMM}/variaveis/{variavel_ipca_12m}` | Variável **[A CONFIRMAR — Etapa 2]** |
| Selic meta ✅ | `GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados` | `formato=json`, `dataInicial=DD/MM/AAAA`, `dataFinal=DD/MM/AAAA`. A resposta traz **datas futuras** até a próxima reunião do Copom (teste: 01/11/2026–31/01/2027 → última data 27/01/2027); tratamento na regra Bronze → Silver 7 |
| Câmbio dólar ✅ | `GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.10813/dados` | Mesmos parâmetros SGS; cotação de **compra**, R$/US$ (teste: 5,7401 em 11/12/2026, contra 5,7407 da série 1, venda) |

**Estratégia de lotes:** descobrir municípios via Localidades, fracionar consultas municipais por indicador, período e grupos configuráveis de códigos; em caso de timeout/erro de volume, reduzir o tamanho. Valores operacionais iniciais em `config/parametros.py`: `TIMEOUT_REQUISICAO_S = 30`, `MAX_TENTATIVAS = 3` (espera progressiva para HTTP 429, 5xx e timeout) e `TAMANHO_LOTE_IBGE = 50` códigos de município por requisição e período. São **valores de partida, a ajustar com base nos testes da Etapa 2**, não limites conhecidos das APIs. Registrar falhas definitivas. Para BCB, usar datas obrigatórias, intervalos dentro do limite indicado no briefing, sem solicitar período maior do que o suportado.

**Periodicidade esperada:** câmbio possui observações diárias; mudanças da Selic seguem reuniões do Copom; IPCA é mensal; população e PIB são anuais. Reexecuções semanais sem resposta nova são normais e devem ser registradas, não tratadas como erro.

## 4. Modelo físico proposto

Tipos e nomes são o contrato inicial da implementação; alterações devem atualizar esta SPEC no mesmo commit. Os nomes `nota_populacao`, `nota_crescimento`, `nota_pib_habitante` e `nota_final` são obrigatórios em toda a documentação e na Gold.

### 4.1. Bronze: dado original

**`bronze.controle_execucao`** — uma linha por execução do pipeline.

| Coluna | Tipo / restrição | Descrição |
|---|---|---|
| `run_id` | `UUID PRIMARY KEY` | Identificador da execução |
| `iniciado_em` | `TIMESTAMPTZ NOT NULL` | Início em UTC |
| `finalizado_em` | `TIMESTAMPTZ` | Fim em UTC |
| `status` | `TEXT NOT NULL` | Estado de execução, incluindo sucesso sem alterações |
| `origem_gatilho` | `TEXT NOT NULL CHECK (origem_gatilho IN ('n8n', 'manual'))` | Fonte do disparo |
| `chamadas_realizadas` | `INTEGER NOT NULL DEFAULT 0` | Total de chamadas realizadas |
| `respostas_novas` | `INTEGER NOT NULL DEFAULT 0` | Novas versões persistidas |
| `respostas_inalteradas` | `INTEGER NOT NULL DEFAULT 0` | Requisições sem mudança de payload |
| `erros` | `INTEGER NOT NULL DEFAULT 0` | Ocorrências com erro |
| `mensagem_erro` | `TEXT` | Diagnóstico sem segredos |

**`bronze.api_respostas`** — respostas bem-sucedidas e válidas; versão anterior nunca descartada.

| Coluna | Tipo / restrição | Descrição |
|---|---|---|
| `id` | `BIGSERIAL PRIMARY KEY` | Identificador da coleta |
| `run_id` | `UUID NOT NULL REFERENCES bronze.controle_execucao(run_id)` | Execução que armazenou esta versão |
| `fonte` | `TEXT NOT NULL` | `IBGE` ou `BCB` |
| `recurso` | `TEXT NOT NULL` | `localidades`, `populacao`, `populacao_censo_2022`, `pib`, `va`, `ipca`, `ipca_12m`, `selic`, `cambio` |
| `endpoint` | `TEXT NOT NULL` | Rota efetivamente chamada |
| `parametros` | `JSONB NOT NULL` | Filtros, período e códigos enviados |
| `periodo_referencia` | `TEXT` | Ano, mês ou janela consultados |
| `payload` | `JSONB NOT NULL` | Estrutura e valores recebidos **sem transformação de negócio** |
| `hash_payload` | `TEXT NOT NULL` | Digest da forma canônica do JSON |
| `coletado_em` | `TIMESTAMPTZ NOT NULL` | Horário da ingestão em UTC |

**Hash canônico:** calcular `hash_payload` a partir de uma serialização do JSON com **chaves ordenadas e sem espaços supérfluos**, antes da comparação de versões. Reordenar chaves sem alterar valores não deve gerar nova versão. Considerar `fonte + recurso + endpoint + parametros + periodo_referencia` ao comparar coletas; payload idêntico para a mesma consulta incrementa `respostas_inalteradas`, sem inserção redundante. JSONB preserva a estrutura e os valores, mas não necessariamente a ordem textual das chaves e os espaços do corpo HTTP. Bronze **não pode** sofrer `DROP`, `TRUNCATE` ou exclusão do histórico.

### 4.2. Silver: dimensões e fatos

| Tabela | Chave principal / colunas principais | Origem |
|---|---|---|
| `silver.dim_regiao` | `cod_regiao TEXT PK`, `nome_regiao TEXT` | Localidades |
| `silver.dim_estado` | `cod_uf CHAR(2) PK`, `sigla CHAR(2)`, `nome_estado TEXT`, `cod_regiao TEXT FK` | Localidades |
| `silver.dim_regiao_intermediaria` | `cod_regiao_intermediaria TEXT PK`, `nome_regiao_intermediaria TEXT`, `cod_uf CHAR(2) FK` | Localidades |
| `silver.dim_regiao_imediata` | `cod_regiao_imediata TEXT PK`, `nome_regiao_imediata TEXT`, `cod_regiao_intermediaria TEXT FK` | Localidades |
| `silver.dim_municipio` | `cod_municipio CHAR(7) PK`, `nome_municipio TEXT`, `nome_normalizado TEXT`, `cod_uf CHAR(2) FK`, `cod_regiao_intermediaria TEXT FK`, `cod_regiao_imediata TEXT FK` | Localidades |
| `silver.dim_calendario` | `data_ref DATE PK`, `ano SMALLINT`, `mes SMALLINT` | Todas as datas diárias das séries e seus limites; inclui datas mensais |
| `silver.fato_indicador_municipal` | `cod_municipio CHAR(7) FK`, `indicador TEXT`, `ano SMALLINT`, `valor NUMERIC(20,3)`, `unidade TEXT`, `bronze_id BIGINT FK`; PK (`cod_municipio`, `indicador`, `ano`) | Censo 2022, estimativas, PIB, VA total/industrial/serviços |
| `silver.fato_indicador_macro` | `data_ref DATE FK`, `indicador TEXT`, `frequencia CHAR(1) CHECK (frequencia IN ('D', 'M', 'A'))`, `valor NUMERIC(20,6)`, `unidade TEXT`, `bronze_id BIGINT FK`; PK (`data_ref`, `indicador`) | IPCA mensal/12m, Selic e dólar |

**Observações de modelagem:** `silver.dim_calendario` cobre **todo o intervalo diário** das séries, mesmo quando não há cotação em fins de semana ou feriados, para suportar as FKs dos fatos. `bronze_id` aponta para `bronze.api_respostas.id`. Fatos municipais usam `ano` como período, sem inventar um dia do ano. A distinção dos indicadores `populacao_censo_2022` e `populacao_estimada` é obrigatória; assim, registros de 2022 de fontes diferentes não colidem.

**Regras Bronze → Silver:**

1. Aplanar JSON aninhado do IBGE em `localidade + período + indicador + valor`; a validação de formato ocorre na Etapa 2.
2. Ler **códigos IBGE como texto antes de qualquer conversão** (`dtype=str` para cargas tabulares); validar os vínculos município/UF/regiões e preservar os zeros à esquerda quando aplicáveis.
3. Converter `-`, `...`, string vazia e valores não numéricos em `NULL`, contando ocorrências em log; nunca tratar ausência como zero.
4. PIB do agregado 5938: usar unidade original do briefing (mil R$), converter **uma única vez para BRL** na fato municipal. Para variáveis de VA, verificar unidade **[A CONFIRMAR — Etapa 2]** antes de converter; `valor` usa `NUMERIC`, sem conversão silenciosa.
5. Censo 2022 e estimativas são indicadores distintos; a regra de crescimento é `Censo 2022 → estimativa posterior válida`. Nunca atravessar o Censo combinando estimativas de bases diferentes.
6. Preservar `nome_municipio` como recebido (com acentos) para exibição; gerar `nome_normalizado` em maiúsculas e sem acentos exclusivamente para busca e junção.
7. Preservar observações diárias reais do câmbio e publicações da Selic por data; guardar IPCA com referência no início do mês, sem inventar observações em dias faltantes. **Selic (SGS 432):** a Bronze guarda a resposta como veio, inclusive datas futuras; a Silver só aceita `data_ref <= (now() AT TIME ZONE 'America/Sao_Paulo')::date` (o banco opera em UTC: depois das 21h em São Paulo, `current_date` já é o dia seguinte).
8. Deduplicar/atualizar por `UPSERT (INSERT ... ON CONFLICT)`: as chaves específicas de cada tabela vêm exclusivamente de `CHAVES_POR_TABELA`, com precedência do `bronze_id` mais recente para fatos revisados. Reaproveitar `CONVERSAO_TIPOS` para mapeamentos compatíveis com PostgreSQL, tratando identificadores como `TEXT` e valores como `NUMERIC`.

### 4.3. Gold: consumo

**`gold.indicadores_municipio`** — uma linha por município, com:

| Grupo | Colunas (tipo previsto) |
|---|---|
| Identificação | `cod_municipio CHAR(7) PK`, `nome_municipio TEXT`, `nome_normalizado TEXT`, `cod_uf CHAR(2)`, `cod_regiao_intermediaria TEXT`, `cod_regiao_imediata TEXT` |
| Demografia | `populacao_atual NUMERIC`, `ano_pop_atual SMALLINT`, `populacao_censo2022 NUMERIC`, `ano_pop_censo SMALLINT`, `crescimento_pop_anual_pct NUMERIC` |
| Economia | `pib_total_brl NUMERIC`, `ano_pib SMALLINT`, `pib_habitante_aprox_brl NUMERIC`, `ano_pop_denominador SMALLINT`, `pib_hab_aproximado BOOLEAN` |
| Composição VA | `va_total_brl NUMERIC`, `va_industria_brl NUMERIC`, `va_servicos_brl NUMERIC NULL`, `participacao_industria_va NUMERIC`, `alerta_pib_industrial BOOLEAN NULL` |
| Regras | `elegivel BOOLEAN`, `motivo_inelegibilidade TEXT`, `atualizado_em TIMESTAMPTZ` |

**PIB/habitante:** selecionar a população de mesmo ano-base do PIB quando ela existir na Silver, oriunda do Censo 2022 ou da estimativa daquele ano. Quando houver Censo e estimativa para o mesmo ano-base do PIB, priorizar a **população do Censo (contagem, não projeção)** e definir `pib_hab_aproximado = false`. Em ausência de população do mesmo ano, usar a estimativa mais recente e definir `pib_hab_aproximado = true`; caso os anos coincidam, `false`. Sempre exibir `ano_pib` e `ano_pop_denominador`, e nunca chamar a proxy de PIB per capita oficial.

**Alerta industrial:** `participacao_industria_va = va_industria_brl / va_total_brl` se `va_total_brl > 0`; `alerta_pib_industrial = participacao_industria_va > LIMIAR_VA_INDUSTRIA`. O limiar vem de `config/parametros.py` e será calibrado na Etapa 5 pela distribuição dos municípios elegíveis (candidato: percentil 90); registrar na documentação o valor efetivamente selecionado. Se o VA não estiver disponível, manter `alerta_pib_industrial = NULL` e evidenciar dados insuficientes. A flag não interfere no cenário base.

**`gold.ranking_expansao`** — uma linha por município elegível, com:

| Grupo | Colunas (tipo previsto) |
|---|---|
| Identificador | `cod_municipio CHAR(7) PK` |
| Valores brutos | `valor_populacao NUMERIC`, `valor_crescimento NUMERIC`, `valor_pib_habitante NUMERIC` |
| Notas | `nota_populacao NUMERIC`, `nota_crescimento NUMERIC`, `nota_pib_habitante NUMERIC`, `nota_final NUMERIC` |
| Contribuições | `contrib_populacao NUMERIC`, `contrib_crescimento NUMERIC`, `contrib_pib_habitante NUMERIC` |
| Ordenação | `posicao INTEGER`, `calculado_em TIMESTAMPTZ` |
| Pesos aplicados (auditoria) | `peso_populacao NUMERIC`, `peso_crescimento NUMERIC`, `peso_pib_habitante NUMERIC` |
| Transparência | `alerta_pib_industrial BOOLEAN NULL`, `pib_hab_aproximado BOOLEAN` |

Notas: `PERCENT_RANK() OVER (ORDER BY valor) * 100`, entre municípios elegíveis e por critério. Em caso de valores constantes no critério, atribuir 50 (inclusive universo com um único município). `contrib_* = peso_* × nota_*`; `nota_final` é a soma das três contribuições. Empates em `nota_final`: `cod_municipio` crescente. **Não arredondar antes da ordenação**. Pesos e faixa vêm apenas da configuração vinculada ao PRD.

**`gold.ranking_sensibilidade`** — uma linha por `cod_municipio + cenario` (PK composta), com `cod_municipio CHAR(7)`, `cenario TEXT`, `nota_final_cenario NUMERIC`, `posicao_cenario INTEGER NULL`, `vezes_top10 SMALLINT`, `classificacao_robustez TEXT`, `calculado_em TIMESTAMPTZ`. Cenários: `base`, `pesos_iguais`, `populacao_mais_10pp`, `crescimento_mais_10pp`, `pib_habitante_mais_10pp`, `sem_alerta_pib_industrial`. Nos cenários de peso alterado, um critério recebe +10 p.p. e cada outro perde 5 p.p.; pesos somam 1. No cenário `sem_alerta_pib_industrial`, remover da classificação apenas municípios com `alerta_pib_industrial = true`; `NULL` (sem VA) não exclui. Recalcular as notas com `PERCENT_RANK()` entre os municípios remanescentes, mantendo os pesos-base. Os municípios excluídos permanecem na tabela com `posicao_cenario = NULL` e `nota_final_cenario = NULL`. `vezes_top10` mede quantos dos **6 cenários** incluem o município nas 10 primeiras posições; exclusão conta como fora do top 10, e `classificacao_robustez = robusto` exige presença no top 10 dos seis cenários. `vezes_top10` e `classificacao_robustez` são atributos do município, repetidos em todas as linhas de cenário para facilitar a leitura no Streamlit; devem ser idênticos entre as linhas do mesmo município.

**`gold.contexto_macro`** — uma linha por mês com `mes_referencia DATE PRIMARY KEY`, `mes_completo BOOLEAN NOT NULL`, `selic_media_mes_pct_aa NUMERIC`, `selic_fim_mes_pct_aa NUMERIC`, `cambio_medio_mes NUMERIC`, `ipca_mes_pct NUMERIC`, `ipca_12m_pct NUMERIC`, `juro_real_aprox_pct_aa NUMERIC`, `atualizado_em TIMESTAMPTZ`.

- **Janela:** 36 meses civis até o último mês fechado, inclusive; mês corrente jamais entra nas agregações mensais. As linhas publicadas devem ter `mes_completo = true`.
- **Câmbio:** média aritmética das observações diárias válidas do mês da SGS 10813 (cotação de **compra**, R$/US$); não fabricar cotações nos dias sem observação. Rotular no painel como "dólar comercial — compra".
- **Selic:** média das observações disponíveis no mês e último valor válido até o fim do mês para `selic_fim_mes_pct_aa`. Confirmar comportamento quando a série não apresentar observação no mês **[A CONFIRMAR — Etapa 2]**; não presumir periodicidade diária de alteração da meta.
- **Inflação/juro:** IPCA mensal e IPCA acumulado 12 meses (variável **[A CONFIRMAR — Etapa 2]**). `juro_real_aprox_pct_aa = selic_fim_mes_pct_aa − ipca_12m_pct`, como **aproximação por diferença de taxas**, não juro real exato.
- **Interpretação:** cenário macro é **nacional, informativo**, e não alimenta `nota_final`.

**Regras Silver → Gold:** selecionar ano-base apropriado e populações válidas; calcular crescimento Censo → estimativa, PIB calculado por habitante e alertas; atribuir elegibilidade; produzir notas, contribuições e cenários; agregar macro mensal; preservar `atualizado_em` e auditabilidade. Reprocessar Gold inteira somente na condição objetiva descrita no §5, de modo transacional.

## 5. Estratégia de cargas e automação

**Reaproveitamento da Fase 1 (com adaptação obrigatória):** reaproveitar a estrutura de `main.py` (orquestração), `carga_bronze.py`, `carga_silver.py`, `carga_gold.py`, `correcao_texto.py`, `test_silver.py`, `test_gold.py`, `CHAVES_POR_TABELA` e `CONVERSAO_TIPOS`. **Não portar nem criar `drop_bronze.py`:** agora a Bronze é histórica, não transitória.

**Carga inicial:** descobrir, na Etapa 2, períodos válidos; coletar Censo 2022, estimativa mais recente, PIB e VA do último ano, e período macro de meses fechados. O pipeline deve **persistir cada resposta na Bronze imediatamente após recebê-la**, lote a lote, sem acumular a extração inteira em memória. Usar operações em lote (ex.: `psycopg2.extras.execute_values`), não inserções linha a linha.

**Gatilho de atualização:** a Silver e a Gold são atualizadas quando `bronze.controle_execucao.respostas_novas > 0` ou quando a execução for manual com recálculo forçado (parâmetro `FORCAR_RECALCULO` em `config/parametros.py`).

**Silver incremental:** `UPSERT / INSERT ... ON CONFLICT` em cada dimensão/fato, usando as chaves definidas em `CHAVES_POR_TABELA` como fonte única. Reprocessar registros corrigidos com rastreabilidade por `bronze_id`, mantendo respostas históricas na Bronze.

**Gold transacional:** rankings são relativos a todo o conjunto elegível; em uma única transação, recalcular `gold.indicadores_municipio`, `gold.ranking_expansao`, `gold.ranking_sensibilidade` e `gold.contexto_macro` quando o gatilho de atualização acima for atendido e publicar sem estado intermediário. Para substituições completas, usar `DELETE + INSERT` **na mesma transação**, sem `DROP TABLE`; manter índices, permissões, views e disponibilidade para o Streamlit. Diferentemente da Fase 1, não usar `DROP + CREATE + INSERT`, que pode remover grants/views e causar indisponibilidade. Caso ocorra erro, aplicar `ROLLBACK` preservando a versão anterior.

**Incremental e controle:** consultar catálogo de períodos, consultar a janela de recaptura `JANELA_RECAPTURA` configurável em `config/parametros.py` para revisões, comparar escopo da requisição + `hash_payload` canônico e armazenar versões alteradas. Atualizar `bronze.controle_execucao` com `run_id`, início/fim, `status`, `origem_gatilho`, `chamadas_realizadas`, `respostas_novas`, `respostas_inalteradas`, `erros` e `mensagem_erro`. **Zero respostas novas** não é falha: deve produzir execução de sucesso sem atualização da Silver/Gold, exceto em execução manual com `FORCAR_RECALCULO` ativo.

**n8n (proposta técnica):** `Schedule Trigger` semanal → `HTTP Request` com credencial segura para disparar `workflow_dispatch` no GitHub Actions → consultar estado da Action até conclusão → registrar sucesso/erro. O pipeline Python grava métricas em `bronze.controle_execucao`. O n8n deve exportar workflow sem credenciais; validar a viabilidade do gatilho e do retorno de estado na Etapa 6.

## 6. Estrutura do repositório

```text
radar_expansao/
├── README.md
├── prd.md
├── spec.md
├── agents.md
├── config/
│   └── parametros.py         # Fonte única de parâmetros; implementar nas próximas etapas
├── prompts/
│   ├── etapa_01_planejamento.md
│   ├── etapa_01_revisao_documentacao.md
│   └── etapa_01_ajustes_validacao.md
├── src/
│   ├── ingestao/             # Clientes de API, Bronze, controle de execução
│   ├── transformacao/        # Silver, Gold e validações
│   └── app/                  # Streamlit: leitura apenas da Gold
├── n8n/                      # Workflow .json e evidências
├── requirements.txt
├── .env.example
└── .gitignore
```

O arquivo `config/parametros.py` está **previsto**, não foi implementado na Etapa 1; os nomes e regras documentais já são obrigatórios. Não criar `drop_bronze.py`.

## 7. Execução prevista (etapas seguintes)

1. Criar ambiente virtual com `python -m venv .venv`, ativar e instalar `pip install -r requirements.txt`.
2. Copiar `.env.example` para `.env` e preencher `DATABASE_URL` em ambiente local, sem publicar.
3. Aplicar DDL versionado que cria schemas/tabelas, depois executar módulo de ingestão → transformação Silver → Gold.
4. Executar `streamlit run src/app/app.py`, após implementação, e testar dashboard.
5. Programar n8n + Action após validação manual de ponta a ponta.

**Observação:** nomes de scripts/DDL definitivos serão fixados quando forem criados na Etapa 3; esta SPEC estabelece contratos, não afirma que os comandos de ETAPAS 3–7 já funcionam.

## 8. Testes e qualidade

- **APIs (Etapa 2):** confirmar códigos e endpoints, variáveis adicionais, períodos, unidades, timeout, respostas inválidas e limites de lotes; não presumir resultados.
- **Bronze:** JSON íntegro, hash estável quando apenas a ordem das chaves muda, metadados e `run_id` válidos; histórico imutável e métricas em `bronze.controle_execucao`.
- **Silver:** FKs válidas, `frequencia` em `('D', 'M', 'A')`, `dim_calendario` cobrindo dias de séries, chaves de `CHAVES_POR_TABELA` únicas, ausências tratadas, identificadores como texto, conversão monetária única e rastreabilidade `bronze_id`.
- **Crescimento:** Censo 2022 e estimativa posterior positivos e válidos; nenhum crescimento atravessando mudança de base de estimativas; município sem Censo não elegível.
- **Gold:** pesos somam 1; `nota_populacao`, `nota_crescimento`, `nota_pib_habitante`, `nota_final` entre 0–100; contribuições somam `nota_final` em tolerância definida; desempate determinístico; indicador `pib_hab_aproximado` condiz com os anos; `vezes_top10` e `classificacao_robustez` idênticos entre as linhas de cenário do mesmo município.
- **Elegibilidade:** municípios acima do limite do PRD (incluindo a capital, se atender a condição) não podem compor os elegíveis; filtro referenciado à **última estimativa**.
- **Robustez:** cenários de `gold.ranking_sensibilidade` coerentes; `vezes_top10` e `classificacao_robustez` verificáveis em todos os seis cenários; exclusão somente com alerta verdadeiro, alerta nulo mantido, notas recalculadas entre remanescentes, `posicao_cenario` e `nota_final_cenario` nulas nos excluídos; excluídos contam como fora do top 10.
- **Spearman (Etapa 5):** calcular correlações pareadas das notas nos elegíveis, documentando sinal e magnitude; se `|rho| > 0,7`, registrar risco de contagem dupla, sem ajuste automático de peso.
- **Reprodutibilidade:** duas execuções seguidas com `FORCAR_RECALCULO` ativo e sem dado novo produzem o mesmo top 10, as mesmas notas e as mesmas posições; carga Silver idempotente; substituição Gold é atômica e não derruba objetos persistentes.
- **Macro:** nenhuma data de Selic posterior a hoje (data de São Paulo) na Silver; câmbio rotulado como cotação de compra; 36 meses fechados, `mes_completo` consistente, Selic média/fim de mês, câmbio médio, IPCA mensal/12m e juro real aproximado rotulado; valores ausentes tratados como ausentes.
- **Segurança:** `.env` ignorado, segredos ausentes de repositório, exports e logs; n8n registra execução com sucesso e eventual ausência de novidades.

## 9. Dependências e decisões pendentes

**Verificações obrigatórias na Etapa 2:**

1. Variáveis, disponibilidade e unidades do **VA total, industrial e de serviços** no agregado 5938 **[A CONFIRMAR — Etapa 2]**.
2. Variável e disponibilidade do **IPCA acumulado em 12 meses** no agregado 7060 **[A CONFIRMAR — Etapa 2]**.
3. Rotas e hierarquia intermediária/imediata da API Localidades **[A CONFIRMAR — Etapa 2]**.
4. Anos disponíveis, unidade dos indicadores, volume viável por lote e formato efetivo dos endpoints IBGE/BCB **[A CONFIRMAR — Etapa 2]**.
5. Método para meses sem publicação da série Selic, ao derivar média e fim de mês **[A CONFIRMAR — Etapa 2]**.
6. Cobertura de municípios, dados de VA e universo de elegíveis, apenas após coleta real **[A CONFIRMAR — Etapa 2]** (quantitativos finais dependem também da transformação posterior).

**Resolvidas com evidência de teste (v1.3)** — testado em 13/12/2026 na branch `feat/radar-v1.2` (`docs/REFERENCIA_APIS.md`, commit `c74afb5`):

- População municipal do Censo 2022: agregado 4714, variável 93, `localidades=N6[all]`, 1 chamada (§3).
- SGS 10813: cotação de compra, R$/US$ (§3 e §4.3).
- SGS 432: traz datas futuras; descarte na Silver pela data de São Paulo (§4.2, regra 7).

**Dependências posteriores:** validar host/porta e conectividade Supabase na Etapa 3; calibrar e documentar `LIMIAR_VA_INDUSTRIA`, análise Spearman e tolerâncias de cálculo na Etapa 5; testar n8n e GitHub Actions na Etapa 6. Atualizar SPEC no mesmo commit de qualquer alteração de modelo, endpoint, regra ou arquitetura.

## Histórico de alterações

- **v1.1 — 14/12/2026:** especifica fontes adicionais do Censo, VA e IPCA 12m; dimensões geográficas, auditoria de execução, hash canônico, Gold explicável e sensibilidade, contexto macro mensal fechado, mudanças de carga da Fase 1 e testes/pendências. (D1–D11; Incoerências 1–4)
- **v1.2 — 14/12/2026:** padroniza registros de prompts, define parâmetros operacionais iniciais e gatilho de recálculo, consolida persistência dos atributos de robustez e aprova as regras de exclusão industrial e precedência censitária. (A1–A5; B1–B2)
- **v1.3 — 14/12/2026:** incorpora soluções testadas na branch `feat/radar-v1.2`: endpoint do Censo 2022 (agregado 4714, variável 93), SGS 10813 como cotação de compra e filtro das datas futuras da SGS 432 na Silver, com teste correspondente; remove as verificações 1 e 4 do §9 e renumera as demais.
