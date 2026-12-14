# PROMPT — Manutenção da documentação da Etapa 1 | Radar de Expansão

## Papel
Você é um engenheiro e analista de dados sênior revisando a documentação de planejamento de um projeto acadêmico (Projeto Integrador — Fase 2). Sua tarefa é ATUALIZAR os três arquivos anexados (prd.md, spec.md, agents.md) incorporando uma revisão técnica já aprovada pelo time. Não é para reescrever o projeto do zero.

## Contexto do projeto
- Projeto: Radar de Expansão. Cliente: rede fictícia de farmácias. Recorte do MVP: municípios do estado de São Paulo (UF 35), entre 50 mil e 500 mil habitantes.
- Objetivo: ranking exploratório dos 10 municípios mais atrativos para avaliação de abertura de lojas e painel com contexto macroeconômico (IPCA, Selic, dólar).
- Stack: Python + requests + pandas, PostgreSQL no Supabase, arquitetura Bronze → Silver → Gold, n8n (agendamento) + GitHub Actions (execução), Streamlit Cloud (painel).
- Fontes: IBGE (Localidades; agregados 6579 população, 5938 PIB municipal, 7060 IPCA) e BCB/SGS (432 Selic, 10813 dólar).
- Fase 1 (Radar Legislativo), cujos componentes serão reaproveitados: main.py (orquestração), carga_bronze.py, drop_bronze.py, carga_silver.py, carga_gold.py, correcao_texto.py (normalização: maiúsculas e sem acento), test_silver.py, test_gold.py, dicionário CHAVES_POR_TABELA (chaves de deduplicação por tabela) e mapeamento CONVERSAO_TIPOS (tipos pandas → PostgreSQL). Na Fase 1, a Bronze era transitória (excluída ao fim da execução), Silver e Gold eram recriadas com DROP + CREATE + INSERT, e o processamento só em memória causou timeouts.
- Estamos na Etapa 1 (Planejamento). Nenhuma API foi testada ainda. A Etapa 2 é a exploração das APIs.

## Regras obrigatórias para esta tarefa
1. Preserve a estrutura, a numeração de seções e todo o conteúdo atual que não for contradito pelas mudanças abaixo. Edite de forma cirúrgica.
2. NÃO invente dados de API: números de agregados ou variáveis não listados aqui, anos disponíveis, unidades, limites de requisição, contagem de municípios. Quando a mudança depender disso, escreva o requisito e marque exatamente com: **[A CONFIRMAR — Etapa 2]**. Inclua também o item na seção de decisões em aberto.
3. Não escreva código Python. Na SPEC, só DDL/SQL ou pseudocódigo curto, quando ajudar a fixar uma regra.
4. Use nomes de colunas e tabelas iguais nos três arquivos (ver "Correções de incoerência entre os documentos", item 1).
5. Escreva em português do Brasil, em tom técnico e objetivo, sem emojis.
6. Atualize a versão de cada arquivo de 1.0 para 1.1, mantenha a data 14/12/2026 e adicione ao final de cada arquivo uma seção "Histórico de alterações" com a linha da v1.1.

## Decisões aprovadas pelo time (aplicar como definitivas)

### D1. Crescimento populacional: Censo 2022 → estimativa mais recente
- Problema: as estimativas municipais do agregado 6579 mudam de base metodológica com o Censo 2022. Uma comparação que atravesse essa mudança mistura crescimento real com a revisão da base, e dois anos seguidos de estimativa formam uma janela curta demais.
- Regra: crescimento anualizado = (P_recente / P_censo2022)^(1 / (ano_recente − 2022)) − 1. P_censo2022 é a população do Censo Demográfico 2022 e P_recente é a estimativa mais recente com valor válido.
- Nunca calcular crescimento entre uma estimativa anterior a 2022 e outra posterior.
- A população do Censo 2022 vem de um agregado do IBGE diferente do 6579: incluir na tabela de fontes do PRD e nos endpoints da SPEC com número de agregado e variável **[A CONFIRMAR — Etapa 2]**.
- Registrar como limitação: data de referência do Censo (1º de agosto de 2022) diferente da data das estimativas (1º de julho), diferença considerada desprezível; e o fato de a estimativa ser um modelo de projeção.
- Elegibilidade: substituir "pelo menos dois anos distintos de estimativa" por "população do Censo 2022 válida e > 0 e estimativa mais recente válida".
- A faixa de 50 mil a 500 mil habitantes continua aplicada à estimativa mais recente.

### D2. Distorção do PIB por habitante: marcação pela composição do valor adicionado (opção 2)
- Problema: municípios com refinaria, polo industrial, centro logístico ou royalties têm PIB por habitante alto que não representa o consumo local. O percentil reduz o tamanho da distorção, mas não muda a ordem.
- Regra: obter do agregado 5938 o valor adicionado bruto total e o da indústria (e, se houver, o de serviços) **[A CONFIRMAR — Etapa 2: variáveis]**. Calcular participacao_industria_va = VA indústria / VA total.
- Criar a flag booleana alerta_pib_industrial = participacao_industria_va > LIMIAR_VA_INDUSTRIA. O limiar é um parâmetro único de configuração, calibrado na Etapa 5 pela distribuição dos municípios elegíveis (sugestão inicial: percentil 90 da participação), com o valor escolhido registrado na documentação.
- A flag NÃO exclui o município e NÃO altera a nota no cenário base. Ela aparece na Gold e no painel, ao lado do município, com texto explicativo.
- Incluir no cenário de sensibilidade (D4) um cenário "sem municípios com alerta_pib_industrial", para mostrar o impacto.
- Documentar como evolução futura (fora do MVP) a troca do PIB total por VA de serviços por habitante.

## Demais melhorias aprovadas

### D3. Denominador do PIB por habitante
O último PIB municipal tem defasagem de alguns anos. Regra: usar como denominador a população do mesmo ano do PIB quando ela existir na Silver (Censo 2022 ou estimativa daquele ano). Se não existir, usar a estimativa mais recente e marcar pib_hab_aproximado = true. Exibir sempre o ano-base do PIB e o ano da população usada. Remover a frase vaga "preferir população do mesmo ano do PIB, se disponível".

### D4. Sensibilidade dos pesos
Pesos base: população 35%, crescimento 35%, PIB por habitante 30%. Criar gold.ranking_sensibilidade com os cenários: base; pesos iguais (1/3 cada); cada critério com +10 p.p. (redistribuindo −5 p.p. nos outros dois); cenário sem municípios com alerta_pib_industrial. Para cada município: posição por cenário, vezes_top10 e classificacao_robustez (ex.: "robusto" se top 10 em todos os cenários). O Streamlit pode oferecer pesos ajustáveis recalculando apenas a soma ponderada das notas já gravadas na Gold, sem acessar Bronze ou Silver.

### D5. Explicação de cada posição
Em gold.ranking_expansao, guardar para cada critério o valor bruto, a nota (0–100) e a contribuição (peso × nota): contrib_populacao, contrib_crescimento, contrib_pib_habitante. O painel deve mostrar barras empilhadas de contribuição por município.

### D6. Definição exata da nota
nota = PERCENT_RANK() OVER (ORDER BY valor) × 100, sobre os municípios elegíveis: o menor valor recebe 0, o maior recebe 100 e valores empatados recebem a mesma nota. Se todos os valores forem idênticos, nota = 50. Incluir no PRD um exemplo numérico com 5 municípios. Python e SQL devem dar o mesmo resultado.

### D7. Correlação entre critérios
Na Etapa 5, calcular a correlação de Spearman entre as três notas dos municípios elegíveis e documentar o resultado. Se |rho| > 0,7 entre dois critérios, registrar o risco de peso em dobro. É um requisito de validação, não de cálculo do ranking.

### D8. Filtro territorial útil com um único estado
Com só SP, os filtros de "região" e "estado" não discriminam nada. Adotar a hierarquia do IBGE de regiões geográficas intermediárias e imediatas (API de Localidades). Trocar ou complementar silver.dim_regiao por dim_regiao_intermediaria e dim_regiao_imediata, com FK em dim_municipio. Ajustar os filtros do painel no PRD.

### D9. Contexto macroeconômico
- A janela de 36 meses termina no último mês fechado. O mês corrente nunca entra em agregações mensais. Incluir a coluna mes_completo na Gold.
- Câmbio e Selic diários: agregar por mês (média; Selic também como valor de fim de mês), com o método documentado.
- Incluir IPCA acumulado em 12 meses (variável do agregado 7060 **[A CONFIRMAR — Etapa 2]**) e juro real aproximado = Selic (fim de mês) − IPCA 12m, com rótulo de aproximação.
- Confirmar se a série 10813 é cotação de compra ou de venda e registrar no rótulo **[A CONFIRMAR — Etapa 2]**.
- Deixar explícito que o contexto macro é nacional, apenas informativo, e não entra na nota.
- Frequência de cada fonte: câmbio diário, Selic por reunião do Copom, IPCA mensal, população e PIB anuais. A maioria das execuções semanais não vai encontrar dado novo, e esse é o comportamento esperado.

### D10. Reaproveitamento da Fase 1 com ajustes (registrar na SPEC e, como regras, no AGENTS)
- drop_bronze.py NÃO deve existir neste repositório. Proibir pelo nome no AGENTS.
- Evitar timeouts: gravar cada resposta na Bronze logo após recebê-la, lote a lote, sem juntar tudo em memória. Inserção em lote (ex.: psycopg2 execute_values), não linha a linha.
- Silver: UPSERT (INSERT ... ON CONFLICT), com chaves vindas de CHAVES_POR_TABELA como fonte única.
- Gold: o ranking depende de todos os municípios ao mesmo tempo, então é recalculado inteiro em UMA transação (DELETE + INSERT). NÃO usar DROP TABLE, que derruba o painel durante a carga e apaga permissões e views no Supabase. Registrar na SPEC por que a estratégia mudou em relação à Fase 1.
- CONVERSAO_TIPOS: reaproveitar, mas ler códigos IBGE como texto (dtype=str) antes de qualquer conversão e mapear valores para NUMERIC.
- correcao_texto.py: manter nome_municipio original, com acentos, para exibição, e criar nome_normalizado (maiúsculas, sem acento) para busca e junção.
- test_silver.py / test_gold.py: manter a estrutura e acrescentar testes de análise: soma dos pesos = 1; notas entre 0 e 100; top 10 idêntico em duas execuções seguidas sem dado novo; município com mais de 500 mil habitantes (ex.: capital) fora dos elegíveis; nenhum crescimento calculado através da mudança de base; contribuições somando a nota final.

### D11. Controle de execução e hash
- Criar bronze.controle_execucao: run_id, iniciado_em, finalizado_em, status, origem_gatilho (n8n/manual), chamadas_realizadas, respostas_novas, respostas_inalteradas, erros, mensagem_erro. É a evidência do critério de aceite do n8n.
- hash_payload calculado sobre o JSON em forma canônica (serialização com chaves ordenadas e sem espaços), para uma reordenação de chaves não gerar versão nova falsa.
- Relacionar bronze.api_respostas a controle_execucao por run_id.

## Correções de incoerência entre os documentos
1. Padronizar os nomes das notas como nota_* nos três arquivos: nota_populacao, nota_crescimento, nota_pib_habitante, nota_final. Eliminar score_*.
2. Fonte única dos parâmetros do ranking (pesos, faixa populacional, LIMIAR_VA_INDUSTRIA, janela macro): um módulo de configuração (ex.: config/parametros.py). As colunas de peso na Gold servem apenas como registro dos valores usados em cada execução. O PRD e a SPEC citam essa fonte em vez de repetir os valores em vários lugares, mantendo os valores base declarados uma única vez no PRD.
3. silver.dim_calendario gerada para todo o intervalo diário coberto pelas séries (por causa das chaves estrangeiras de Selic e câmbio). Definir frequencia em ('D', 'M', 'A').
4. Definir "últimos 36 meses" conforme D9.

## Onde aplicar (orientação, não limitação)
- prd.md: fontes (§4), elegibilidade e ranking (§5, com D1, D2, D3, D6), filtros (D8), critérios de aceite (§7, incluindo sensibilidade, flag e controle de execução), riscos (§8, defasagem, mudança de base, distorção industrial, correlação), decisões em aberto (§10), evoluções futuras (faixa etária 60+ do Censo 2022 e concorrência/farmácias por habitante, fora do MVP).
- spec.md: endpoints (Censo 2022, variáveis de VA, IPCA 12m), modelo físico (controle_execucao, hierarquia territorial, colunas novas da Gold, ranking_sensibilidade), estratégias de carga (D10), hash (D11), testes, frequência das fontes, decisões em aberto.
- agents.md: regras de reaproveitamento da Fase 1 (D10), proibição do drop_bronze.py, fonte única de parâmetros, obrigação de marcar [A CONFIRMAR — Etapa 2] em vez de supor dados de API, padrão de nomes nota_*.

## Formato da resposta
1. Os três arquivos COMPLETOS e atualizados, cada um num bloco próprio, na ordem prd.md, spec.md, agents.md, prontos para substituir os atuais.
2. Uma tabela "Resumo das alterações" com: arquivo | seção | o que mudou | decisão de origem (D1–D11 ou Incoerência 1–4).
3. A lista consolidada de todos os itens marcados [A CONFIRMAR — Etapa 2].
4. Uma lista "Conflitos ou dúvidas encontradas": qualquer ponto em que uma instrução deste prompt contradisse o conteúdo atual, ou que você não conseguiu aplicar sem supor algo. Não resolva esses casos por conta própria; descreva-os.