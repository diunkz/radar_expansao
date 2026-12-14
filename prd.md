# PRD — Radar de Expansão: Rede VitaFarma

## 1. Contexto e Cliente
- **Consultoria:** Bússola Pública
- **Cliente:** Rede VitaFarma (rede fictícia de farmácias de médio porte)
- **Vertical:** Varejo Farmacêutico
- **Escopo Geográfico:** Brasil inteiro (5.570 municípios), com filtros por Região e Unidade Federativa (UF).

## 2. O Problema Atual
A Rede VitaFarma planeja abrir **5 novas unidades no próximo ano** fora das grandes capitais, onde o custo de ponto comercial e a saturação de grandes redes (como RaiaDrogasil e Pague Menos) comprimem a margem.

Hoje, a diretoria de expansão escolhe cidades no *feeling* — baseada em indicações informais ou na movimentação de concorrentes. Isso gera dois riscos caros:
1. Abrir lojas em cidades grandes demais e já saturadas.
2. Abrir lojas em cidades pequenas sem massa crítica ou poder de compra para sustentar o estoque farmacêutico.

Além disso, a diretoria não cruza o potencial da cidade com o **momento macroeconômico** (juros para financiar a obra/estoque, inflação comprimindo o consumo e dólar encarecendo medicamentos e insumos importados).

## 3. Perguntas de Negócio
O Radar de Expansão deve responder de forma direta:
1. **Candidatas à expansão:** Quais são os melhores municípios de porte médio (entre 50 mil e 500 mil habitantes) para abrir as próximas 5 unidades?
2. **Crescimento demográfico:** Quais cidades médias estão crescendo mais rápido em população nos últimos anos?
3. **Poder de compra:** Quais cidades médias possuem PIB per capita acima da média do seu estado?
4. **Visão regional:** Quais estados e regiões concentram mais municípios com alto potencial farmacêutico?
5. **Timing macroeconômico:** A taxa Selic, o IPCA e o dólar nos últimos 12 meses favorecem financiar a expansão agora ou adotar postura conservadora?

## 4. Critérios e Fórmula do Ranking (Score de Expansão)
O ranking avalia os 5.570 municípios e destaca prioritariamente **cidades médias em crescimento** (faixa-alvo de **50.000 a 500.000 habitantes**), mas mantém todos os municípios na base para permitir comparações e filtros no dashboard.

A nota final (`score_expansao`, de 0 a 100) é calculada por média ponderada de 4 critérios normalizados (escala 0 a 100 via percentil/min-max dentro do universo analisado):

| Critério | Peso | Justificativa de Negócio (Varejo Farmacêutico) |
| :--- | :---: | :--- |
| **Aderência à Faixa Populacional (50k–500k)** | **30%** | Cidades nessa faixa combinam fluxo constante de clientes com aluguéis mais baixos e menor saturação que capitais. Cidades dentro da faixa recebem pontuação máxima; abaixo de 50k ou acima de 500k sofrem penalização proporcional. |
| **Crescimento Populacional (CAGR / Variação %)** | **30%** | Cidades em expansão demográfica indicam novos bairros, migração econômica e demanda reprimida por serviços de saúde e conveniência. |
| **PIB per Capita** | **25%** | Farmácias têm maior margem em dermocosméticos, higiene e conveniência (MIPs). Um PIB per capita mais alto indica maior ticket médio nesses itens. |
| **Volume Econômico (PIB Total Municipal)** | **15%** | Garante que a cidade tenha escala econômica real e não apenas um PIB per capita distorcido por população muito pequena (ex.: municípios industriais/agrícolas com menos de 15 mil habitantes). |

> **Nota sobre defasagem de dados:** O PIB municipal do IBGE possui defasagem de ~2 anos em relação à estimativa populacional. O cálculo do PIB per capita utilizará sempre o **último ano disponível de PIB** pareado com a **população do mesmo ano**, enquanto o crescimento populacional usará a série histórica mais recente disponível.

## 5. Escopo

### Dentro do Escopo (MVP)
- Ingestão automatizada das APIs oficiais do **IBGE** (Localidades, População Estimada, PIB Municipal, IPCA) e **Banco Central** (Selic e Dólar).
- Lakehouse no **Supabase (PostgreSQL)** organizado em três schemas: `bronze`, `silver` e `gold`.
- Automação semanal via **n8n** com verificação incremental de novos períodos.
- Dashboard público no **Streamlit Cloud** com ranking filtrável por UF/Região, perfil do município, painel macroeconômico e transparência da metodologia de cálculo.

### Fora do Escopo (MVP)
- Mapeamento de concorrentes locais (quantidade de farmácias por CNPJ/CNAE).
- Análise de micro-localização (bairros, ruas ou valor de aluguel por m²).
- Dados demográficos por faixa etária (ex.: população idosa acima de 60 anos — previsto para v2).

## 6. Critérios de Sucesso
- Pipeline executa de ponta a ponta sem erros manuais e sem estourar limites da API do IBGE.
- 100% dos registros da camada `gold` são rastreáveis até os payloads originais na `bronze`.
- Workflow do n8n roda de forma agendada, detecta novos períodos e atualiza as camadas sem duplicar dados.
- Um diretor de expansão consegue abrir o link do Streamlit e, em menos de 30 segundos, identificar o Top 5 de cidades recomendadas e o cenário atual de juros/inflação.