# PRD — Radar de Expansão | Rede de Farmácias

**Versão:** 1.3 (planejamento)  
**Data:** 14/12/2026  
**Cliente:** rede fictícia de farmácias em expansão  
**Recorte do MVP:** municípios do estado de São Paulo (UF 35)  
**Produto:** Radar de Expansão — Bússola Pública

## 1. Contexto e problema

A rede precisa priorizar municípios para análise de abertura de farmácias. Hoje, a escolha pode depender de percepção, sem comparação padronizada de mercado potencial, dinâmica demográfica e condições econômicas. O Radar cria um ranking **exploratório de atratividade socioeconômica** com dados públicos oficiais. Não substitui estudo de ponto comercial ou viabilidade financeira.

## 2. Objetivo e usuários

Entregar um painel público que permita ao time de expansão selecionar **10 municípios paulistas prioritários**, compreender a pontuação de cada cidade e acompanhar o cenário macroeconômico. Usuário principal: gestor de expansão da rede; secundário: analista de inteligência de mercado.

## 3. Perguntas de negócio

1. Quais são os **10 municípios de São Paulo**, entre 50 mil e 500 mil habitantes, mais atrativos para uma avaliação de abertura?
2. Qual é a população, o crescimento populacional desde o Censo 2022 e o PIB (total e calculado por habitante) desses municípios?
3. Por quais critérios, pesos e contribuições cada município recebeu sua posição? Quão estável é o top 10 quando os pesos mudam?
4. Quais municípios merecem atenção porque uma participação industrial elevada pode distorcer a leitura do PIB por habitante?
5. Como Selic, câmbio do dólar e IPCA evoluíram nos **36 meses completos mais recentes**, oferecendo contexto nacional para uma decisão de investimento?

## 4. Dados e indicadores

| Fonte oficial | Indicador | Uso |
|---|---|---|
| IBGE / Localidades | Códigos e nomes de regiões, UFs, municípios, regiões geográficas intermediárias e imediatas | Identificação, hierarquia e filtros territoriais |
| IBGE / Agregado 6579, variável 9324 | Estimativa de população municipal | Tamanho do mercado e população mais recente |
| IBGE / Censo Demográfico 2022 — agregado 4714, variável 93 (✅ testado em 13/12/2026 na branch `feat/radar-v1.2` (`docs/REFERENCIA_APIS.md`, commit `c74afb5`)) | População municipal recenseada em 2022 | Base do crescimento anualizado |
| IBGE / Agregado 5938, variável 37 | PIB municipal a preços correntes (mil R$ segundo o briefing) | PIB total e PIB calculado por habitante |
| IBGE / Agregado 5938 — variáveis **[A CONFIRMAR — Etapa 2]** | Valor adicionado bruto total, industrial e, se disponível, de serviços | Participação industrial e alerta de distorção |
| IBGE / Agregado 7060, variável 63 | IPCA mensal — Brasil | Cenário macroeconômico |
| IBGE / Agregado 7060 — variável **[A CONFIRMAR — Etapa 2]** | IPCA acumulado em 12 meses — Brasil | Inflação em 12 meses e aproximação do juro real |
| BCB / SGS 432 | Meta da Selic (% a.a.); série diária que já traz **datas futuras** até a próxima reunião do Copom (✅ testado em 13/12/2026 na branch `feat/radar-v1.2` (`docs/REFERENCIA_APIS.md`, commit `c74afb5`)) — só entram datas até hoje | Cenário macroeconômico |
| BCB / SGS 10813 | Câmbio dólar — cotação de **compra** (R$/US$) (✅ testado em 13/12/2026 na branch `feat/radar-v1.2` (`docs/REFERENCIA_APIS.md`, commit `c74afb5`)) | Cenário macroeconômico |

**Recorte temporal:** usar a população municipal do Censo 2022 e a estimativa válida mais recente disponível depois de 2022; para PIB e valor adicionado, o último ano válido; para IPCA, Selic e câmbio, uma janela de **36 meses, encerrada no último mês civil completo**. Os períodos, unidades e variáveis efetivamente publicados serão confirmados na Etapa 2. A população e o PIB têm referência anual, o IPCA é mensal, o câmbio tem observações diárias e a meta Selic muda conforme decisões do Copom; não é esperado haver novidade em todas as fontes a cada execução semanal.

## 5. Elegibilidade e ranking

São elegíveis municípios que satisfaçam simultaneamente:

- UF = São Paulo (código IBGE 35);
- estimativa de população **mais recente válida** entre **50.000 e 500.000 habitantes**, limites inclusivos;
- população municipal do **Censo 2022 válida e maior que zero**;
- estimativa válida posterior a 2022, com ano de referência superior a 2022;
- PIB municipal válido e positivo.

**Crescimento populacional anualizado:** `crescimento_pop_anual_pct = 100 × ((P_recente / P_censo2022)^(1 / (ano_recente − 2022)) − 1)`, em que `P_censo2022` é a população do Censo Demográfico 2022 e `P_recente` é a estimativa municipal válida mais recente. **Nunca** calcular crescimento entre uma estimativa pré-Censo 2022 e outra posterior: a revisão da base metodológica poderia ser confundida com crescimento demográfico. A data de referência do Censo (1º de agosto de 2022) difere da das estimativas (1º de julho); para este MVP, a equipe considera a diferença desprezível. A estimativa é uma projeção, não uma nova contagem censitária.

**PIB calculado por habitante:** `pib_habitante_aprox_brl = pib_total_brl / populacao_denominador`. Usar a população do **mesmo ano do PIB** quando existir na Silver (Censo 2022 ou estimativa desse ano). Quando Censo e estimativa estiverem disponíveis para o mesmo ano-base do PIB, usar a **população do Censo (contagem, não projeção)** como denominador e gravar `pib_hab_aproximado = false`. Na ausência de população do mesmo ano, usar a estimativa mais recente e gravar `pib_hab_aproximado = true`; quando os anos coincidirem, `pib_hab_aproximado = false`. Exibir sempre `ano_pib` e `ano_pop_denominador`. O cálculo continua sendo uma **proxy construída pelo projeto**, não o PIB per capita oficial do IBGE.

**Alerta de composição econômica:** calcular `participacao_industria_va = va_industria_brl / va_total_brl` quando o denominador for positivo. Definir `alerta_pib_industrial = participacao_industria_va > LIMIAR_VA_INDUSTRIA`, com o parâmetro calibrado na Etapa 5 pela distribuição dos municípios elegíveis (referência inicial: percentil 90). A marcação **não exclui municípios e não altera `nota_final` no cenário base**. Ela aparece na Gold e no painel, com aviso de que PIB/habitante elevado pode refletir concentração industrial e não consumo local. Se o valor adicionado estiver ausente, o alerta fica indeterminado e não deve ser tratado silenciosamente como falso.

**Nota de cada critério (0 a 100):** `PERCENT_RANK() OVER (ORDER BY valor) × 100`, calculado separadamente entre **todos os municípios elegíveis**. Empates recebem a mesma nota. Se todos os valores de um critério forem idênticos, atribuir 50 pontos a todos. A implementação em Python e SQL deve produzir resultados equivalentes.

**Exemplo fictício de nota populacional, sem dados reais do IBGE:**

| Município fictício | População do exemplo | Ordem estatística | `nota_populacao` |
|---|---:|---:|---:|
| A | 60.000 | 1 | 0 |
| B | 90.000 | 2 | 25 |
| C | 90.000 | 2 (empate) | 25 |
| D | 120.000 | 4 | 75 |
| E | 150.000 | 5 | 100 |

| Critério | Peso base | Justificativa |
|---|---:|---|
| População atual (`nota_populacao`) | **35%** | Dimensiona mercado consumidor potencial |
| Crescimento anualizado (`nota_crescimento`) | **35%** | Identifica mercados em expansão |
| PIB calculado por habitante (`nota_pib_habitante`) | **30%** | Proxy imperfeita de dinamismo econômico/poder de compra |
| **Total** | **100%** | |

**Fórmula:** `nota_final = Σ (peso_criterio × nota_criterio)`. Os pesos base, a faixa populacional, o limiar `LIMIAR_VA_INDUSTRIA` e a janela macro são carregados por uma **única fonte de configuração**, prevista em `config/parametros.py`. O quadro acima registra a decisão de negócio; os valores não devem ser duplicados como constantes em scripts. Os campos `peso_populacao`, `peso_crescimento` e `peso_pib_habitante` na Gold apenas registram os pesos efetivamente aplicados em cada execução.

A Gold deve guardar, por município, os valores brutos `valor_populacao`, `valor_crescimento`, `valor_pib_habitante`, as notas `nota_populacao`, `nota_crescimento`, `nota_pib_habitante` e as parcelas `contrib_populacao`, `contrib_crescimento`, `contrib_pib_habitante`. A soma das contribuições deve ser igual a `nota_final`, com tolerância numérica documentada. Critério de desempate do ranking: `cod_municipio` crescente. O PIB total é exibido, mas não ganha peso adicional.

**Análise de sensibilidade:** publicar `gold.ranking_sensibilidade` com os cenários `base`, `pesos_iguais`, um cenário com **+10 pontos percentuais para cada critério** (redistribuindo **−5 p.p.** para cada um dos outros dois) e `sem_alerta_pib_industrial`. Por município, apresentar `posicao_cenario`, `vezes_top10` e `classificacao_robustez`. No cenário `sem_alerta_pib_industrial`, excluir da classificação apenas municípios com `alerta_pib_industrial = true`; valores `NULL` não excluem. Recalcular as notas com `PERCENT_RANK()` entre os municípios remanescentes, mantendo os pesos-base. Os municípios excluídos permanecem na tabela com `posicao_cenario = NULL` e `nota_final_cenario = NULL`. A robustez considera **os 6 cenários como denominador**, inclusive o de exclusão: município excluído conta como fora do top 10 nesse cenário, e **robusto** significa figurar no top 10 em todos os seis. A interface poderá ajustar pesos recalculando apenas a soma ponderada das notas já presentes na Gold, sem consultar Bronze ou Silver.

Na Etapa 5, calcular e documentar a **correlação de Spearman** entre as três notas nos municípios elegíveis. Se `|rho| > 0,7` para qualquer par, registrar o risco de sobreposição de informação/"peso em dobro". A correlação **não altera automaticamente** a fórmula aprovada.

**Limite analítico:** ranking exploratório e rastreável, não previsão de vendas, demanda farmacêutica ou retorno financeiro.

## 6. Escopo

**Incluído no MVP:**

- Ingestão de APIs oficiais IBGE/BCB em Bronze, Silver e Gold no PostgreSQL/Supabase, preservando respostas brutas e histórico;
- crescimento populacional Censo 2022 → estimativa pós-Censo, PIB calculado por habitante, participação industrial, ranking e sensibilidade dos pesos;
- ranking dos municípios elegíveis de São Paulo, com filtros por município, **região geográfica intermediária e região geográfica imediata**; filtro estadual fica apenas como identificação do recorte;
- dashboard Streamlit público com explicação das notas, **barras empilhadas das contribuições**, alertas industriais e evolução mensal do contexto macroeconômico nacional (incluindo IPCA acumulado 12m e juro real aproximado);
- n8n com agendamento semanal e GitHub Actions para execução do pipeline; controle de execução, identificação de novidades e evidência de execução bem-sucedida;
- uso documentado de IA, commits frequentes e apresentação executiva.

**Fora do MVP:** concorrentes, farmácias por habitante, fluxo de pessoas, renda domiciliar, faixa etária 60+, imóveis, licenciamento sanitário, custos de aluguel, dados privados de vendas, previsão de retorno e recomendações de endereço. A substituição de PIB total por **valor adicionado de serviços por habitante**, a segmentação por faixa etária 60+ do Censo 2022 e a expansão nacional ficam para evolução posterior.

## 7. Critérios de aceite

1. `prd.md`, `spec.md`, `agents.md` e registros de `prompts/` revisados e versionados, com decisões e pendências explícitas.
2. Bronze persiste JSON original de ambas as fontes, endpoint, parâmetros, `hash_payload`, `run_id` e horário da coleta sem descarte de histórico; `bronze.controle_execucao` registra sucessos, ausência de mudanças e erros.
3. Silver mantém dimensões territoriais (incluindo regiões intermediárias/imediatas), calendário diário, fatos tipados, valores ausentes tratados, chaves únicas e origem rastreável na Bronze.
4. Gold publica `indicadores_municipio`, `ranking_expansao`, `ranking_sensibilidade` e `contexto_macro`, com anos e unidades explícitos, parâmetros registrados e ranking determinístico.
5. `nota_populacao`, `nota_crescimento`, `nota_pib_habitante` entre 0 e 100; soma dos pesos = 1; `nota_final` igual à soma de `contrib_populacao`, `contrib_crescimento`, `contrib_pib_habitante` (dentro de tolerância de arredondamento definida).
6. A elegibilidade depende do Censo 2022 e de estimativa posterior, nunca de comparações de estimativas atravessando a mudança de base; cidades acima do teto populacional não constam entre as elegíveis.
7. O Streamlit exibe top 10, filtros geográficos úteis, notas e contribuições, alertas `alerta_pib_industrial`, robustez por cenários, PIB/ano do denominador, séries macro **até o último mês fechado** e sinalização de aproximações.
8. A Etapa 5 registra correlações de Spearman e a calibragem de `LIMIAR_VA_INDUSTRIA`; qualquer `|rho| > 0,7` é relatado sem reponderação automática.
9. O n8n aciona a rotina automaticamente por GitHub Actions; execuções sem novidades encerram com status válido e contadores em `bronze.controle_execucao`, além de workflow JSON exportado e evidência de execução.
10. Duas execuções consecutivas com `FORCAR_RECALCULO` ativo e sem dados novos geram o **mesmo top 10, as mesmas notas e as mesmas posições**; dashboard público, README e apresentação de até seis slides entregues.

## 8. Restrições, riscos e mitigação

- **Defasagem do PIB:** exibir `ano_pib`, `ano_pop_denominador` e `pib_hab_aproximado`; não apresentar a proxy como PIB per capita oficial.
- **Quebra metodológica da população:** usar Censo 2022 como base e estimativa pós-Censo como ponto final; nunca comparar estimativas que atravessem 2022. Diferença de data-base (agosto/julho) assumida desprezível neste estudo; estimativas são projeções e podem mudar.
- **PIB industrial elevado:** mostrar `participacao_industria_va` e `alerta_pib_industrial`; preservar o cenário base e comparar com cenário sem alertas. A ausência de VA não pode ser interpretada como ausência de risco.
- **Correlação de critérios:** avaliar Spearman; apontar possível peso redundante quando `|rho| > 0,7`.
- **Ausências `-` e `...`:** transformar em nulos na Silver; impedir classificação de dados essenciais incompletos.
- **Limites/instabilidade das APIs:** consultas em lotes, timeout, retries, gravação imediata de respostas na Bronze e preservação do último dado válido.
- **Fontes com frequências distintas:** aceitar execuções semanais sem dados novos; nunca incluir o mês corrente em agregações mensais completas.
- **Viés do ranking:** ausência de concorrência, demanda e perfil etário; rotular como triagem preliminar.
- **Credenciais:** apenas variáveis de ambiente, GitHub Secrets e credenciais n8n; nunca no repositório.

## 9. Entregáveis

Repositório `diunkz/radar_expansao`, banco Supabase com schemas Bronze/Silver/Gold, workflow exportado do n8n e execução registrada, Streamlit publicado, documentação e apresentação executiva. A disponibilização dos serviços não implica que as cargas ou o app já estejam implementados.

## 10. Decisões em aberto (validar na Etapa 2)

- Confirmar **variáveis do agregado 5938 para VA total, industrial e eventual VA de serviços** **[A CONFIRMAR — Etapa 2]** e suas unidades.
- Confirmar **variável do agregado 7060 para IPCA acumulado em 12 meses** **[A CONFIRMAR — Etapa 2]**.
- Verificar anos disponíveis para estimativa 6579 e PIB 5938, unidades efetivas, hierarquia geográfica e comportamento real dos endpoints **[A CONFIRMAR — Etapa 2]**.
- Validar capacidade dos lotes IBGE, limites reais de requisição e forma de consulta das séries **[A CONFIRMAR — Etapa 2]**; o tamanho do lote é parâmetro técnico, não limite da API presumido.
- Conferir quantidade de municípios elegíveis e cobertura de VA após normalização **[A CONFIRMAR — Etapa 2]** (contagens reais apenas após a ingestão).
- Confirmar como a série Selic será utilizada em meses sem observação publicada, para média e último valor de mês **[A CONFIRMAR — Etapa 2]**.

**Resolvidas com evidência de teste (v1.3)** — testado em 13/12/2026 na branch `feat/radar-v1.2` (`docs/REFERENCIA_APIS.md`, commit `c74afb5`); na Etapa 2 desta linha, basta repetir a chamada como teste de fumaça:

- **População do Censo 2022 por município:** agregado **4714**, variável **93** (pessoas), consulta única para todos os municípios do país (≈ 2 MB, ≈ 14 s); o recorte de São Paulo é feito na Silver.
- **SGS 10813:** é a cotação de **compra** (R$/US$). Evidência: 5,7401 em 11/12/2026, contra 5,7407 da série 1 (venda) no mesmo dia.
- **SGS 432 (Selic meta):** a série traz **datas futuras** (consulta de 01/11/2026 a 31/01/2027 retornou valores até 27/01/2027). A Bronze guarda a resposta como veio; a Silver descarta datas posteriores a hoje, na data de São Paulo.


## Histórico de alterações

- **v1.1 — 14/12/2026:** atualiza crescimento Censo 2022 → estimativa, alerta de composição industrial do PIB, denominador do PIB/habitante, sensibilidade de pesos, notas/contribuições, filtros geográficos, contexto macro, critérios de aceite, riscos e pendências da Etapa 2. (D1–D9; Incoerências 1–4)
- **v1.2 — 14/12/2026:** define exclusão e recálculo percentílico no cenário industrial, precedência do Censo no PIB/habitante e teste de reprodutibilidade com recálculo forçado. (A4; B1–B2)
- **v1.3 — 14/12/2026:** incorpora soluções já testadas na branch `feat/radar-v1.2`: população do Censo 2022 pelo agregado 4714 (variável 93), SGS 10813 como cotação de compra e descarte das datas futuras da SGS 432. Remove as duas pendências correspondentes do §10.
