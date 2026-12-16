# CONTEXTO.md · Memória viva do projeto

> **Leia este arquivo antes de qualquer tarefa.** Ele vence o `spec.md` e o `prd.md` em caso de conflito. **Atualize ao final de cada etapa** (§1 e §5).

## 1. Estado do projeto

| etapa | status | observação |
|---|---|---|
| 0 · Ambiente e banco | ✅ concluída e validada | critérios de aceite em 15/12 |
| 1 · Ingestão → bronze | ✅ concluída e validada | critérios de aceite em 15/12 |
| 2 · Silver | ✅ concluída e validada | critérios de aceite em 15/12 |
| 3 · Gold | ✅ concluída e validada | critérios de aceite em 15/12 |
| 4 · Automação n8n | ✅ concluída e validada | critérios de aceite em 15/12 |
| 5 · Dashboard Streamlit | ✅ concluída e validada | critérios de aceite em 15/12 |
| 6 · GitHub, README e apresentação | ✅ concluída e validada | critérios de aceite em 15/12; aguarda aprovação |

Legenda: ⬜ não iniciada · 🟡 em andamento · ✅ concluída e validada · 🔴 bloqueada

Já existe: repositório no GitHub com a estrutura de pastas e os documentos `prd.md`, `spec.md` e `agents.md`.

Etapa 0: ambiente UV (Python 3.12), `requirements.txt` e `src/transformacao/aplicar_sql.py`. Supabase com PostgreSQL 17.12. O MCP do Supabase está configurado em `.mcp.json`, mas ainda não foi validado.

Etapa 1: `sql/00_bronze.sql` aplicado e `src/ingestao/ingerir.py`. A bronze tem 19 linhas, com população (2021, 2024–2026), PIB (2021–2023), IPCA (01/2020–11/2026), Selic e dólar (01/01/2020–15/12/2026) e localidades. A linha `id = 1` é a falha forçada no teste de aceite (`execution_id = 'teste-falha-forcada'`), já resolvida pela carga seguinte.

Etapa 2: `sql/01_silver.sql` aplicado e `silver.atualizar()` executada: 5 regiões, 27 estados, 5.571 municípios, 38.994 linhas municipais e 4.452 macro. Nulos: população de Boa Esperança do Norte em 2021 e 2024, e os 11 primeiros meses do IPCA 12m. Boa Esperança do Norte não tem linha de PIB.

Etapa 3: `sql/02_gold.sql` aplicado; `gold.atualizar()` e `gold.validar()` passam. 5.571 municípios em `indicadores_municipio` e 638 no ranking. Cinco primeiros: Itajaí (SC), Parauapebas (PA), São José dos Pinhais (PR), Rio Verde (GO) e Chapecó (SC). Último mês completo (11/2026): **esperar** (só a Selic está favorável).

Etapa 4: `n8n/radar_expansao.json` importado e publicado no n8n local (segunda às 06:00, America/Sao_Paulo). Em 15/12: duas execuções seguidas sem duplicar, falha forçada terminou como erro e uma execução disparada pelo agendamento (horário temporário, 20:14) terminou com sucesso. O agendamento só roda com o computador ligado e o n8n aberto.

O JSON versionado é o baixado pelo menu Download; o print está em `n8n/execucao_sucesso.png`.

Etapa 5: `sql/03_acesso.sql` aplicado (usuário `radar_leitura`, só leitura da gold) e `src/app/app.py` testado localmente. A conexão desse usuário está em `.streamlit/secrets.toml`, fora do Git.

App publicado pelo dono do repositório (o Streamlit exige admin), a partir da branch `feat/radar_expansao_paula`: https://diunkz-radar-expansao-srcappapp-featradar-expansao-paula-gd3mc7.streamlit.app/ . Aberto sem login em 15/12. O app não atualizou sozinho com os pushes de 15/12: depois de mudar o app, o dono precisa fazer **Reboot** no Streamlit Cloud (feito e conferido em 16/12).

Etapa 6: `README.md`, `docs/imagens/`, `apresentacao/radar_expansao.pptx` (6 slides) e `prompts/`. Clone limpo testado no macOS contra o banco atual (não em um Supabase novo nem em Windows). Sem credenciais nos arquivos nem no histórico.

**Próximo passo:** análise do time e, depois, junção na `main` pelo próprio time.

## 2. Projeto e fontes

- **Consultoria:** Bússola Pública. **Produto:** Radar de Expansão. **Cliente:** rede de farmácias.
- **Pergunta principal:** quais municípios médios em crescimento são os melhores candidatos a uma nova unidade?
- **IBGE:** localidades; população (6579/9324, pessoas); PIB municipal (5938/37, mil reais); IPCA (7060/63 e 2265, %).
- **Banco Central (SGS):** meta da Selic (432); dólar compra (10813).
- Endpoints, parâmetros, períodos e limites: `spec.md`.

**O que aprendemos testando as APIs (13/12/2026)**
- População: não há 2022 nem 2023. Último ano: 2026.
- PIB municipal: último ano 2023.
- IPCA 7060: de 01/2020 a 11/2026.
- IBGE devolve HTTP 500 quando o pedido é grande demais.
- Há 5.571 municípios na lista; Boa Esperança do Norte (MT) não tem `microrregiao`, população 2024 nem PIB 2023.
- A Selic (432) traz datas futuras.
- O BCB às vezes responde HTML ou HTTP 503 no lugar de JSON.

## 3. Regras de negócio

- **R1** Entram no ranking municípios com 50.000 a 500.000 habitantes no último ano de população.
- **R2** Pesos: crescimento 40%, PIB per capita 30%, população 30%.
- **R3** Nota de cada critério: percentil de 0 a 100 entre os elegíveis.
- **R4** Crescimento: 2024 → 2026.
- **R5** PIB per capita: PIB 2023 × 1000 ÷ população 2024.
- **R6** Ausente é nulo, nunca zero. Município sem os três critérios fica fora do ranking, com o motivo.
- **R7** Selic, dólar e IPCA são contexto: não entram na nota.
- **R8** Sinal de 12 meses: queda de Selic, IPCA 12m ou dólar é favorável; alta é desfavorável. 2 ou mais favoráveis: expandir agora; senão, esperar.
- **R9** PIB per capita não é renda nem poder de compra.
- **R10** O ranking é triagem de municípios, não escolha de endereço.

Os anos de R4 e R5 avançam sozinhos quando o IBGE publica dados novos (regras G1 e G2 do `spec.md`).

## 4. Dicionário de dados (resumo)

| tabela | 1 linha = |
|---|---|
| `bronze.api_responses` | uma resposta de API |
| `silver.dim_regiao` / `dim_estado` / `dim_municipio` | uma localidade |
| `silver.dim_calendario` | uma data |
| `silver.fato_indicador_municipal` | município + indicador + data |
| `silver.fato_indicador_macro` | indicador + data |
| `gold.indicadores_municipio` | um município |
| `gold.ranking_expansao` | um município elegível |
| `gold.contexto_macro` | indicador + mês |

Colunas e tipos: `spec.md`.

## 5. Decisões

| data | decisão | motivo | quem |
|---|---|---|---|
| 13/12 | Cliente: rede de farmácias | escolha do time | Time |
| 13/12 | Ranking só com 50–500 mil habitantes; pesos 40/30/30 (R1, R2) | foco em cidades médias em crescimento | Time |
| 13/12 | Crescimento 2024→2026 e PIB 2023 ÷ população 2024 (R4, R5) | evita misturar estimativas de antes e depois do Censo 2022 | Time |
| 13/12 | Normalização por percentil (R3) | simples de explicar e resistente a extremos | Time |
| 13/12 | UV, com `requirements.txt` exportado | o desafio exige `requirements.txt` | Time |
| 13/12 | Banco no Supabase | recomendado no desafio | Time |
| 13/12 | n8n local, instalado com Node, executando os scripts Python (substitui o n8n Cloud) | sem assinatura e sem repetir a ingestão no workflow | Time |
| 13/12 | Transformações em SQL puro, em funções do banco | a regra fica em um só lugar | Time |
| 13/12 | Histórico macro desde 01/2020 | início do IPCA 7060 | Time |
| 14/12 | MCP do Supabase só no desenvolvimento; scripts, n8n e Streamlit conectam por `DATABASE_URL` (Session pooler) | o projeto precisa rodar sem a IA e ser reproduzível a partir do Git | Time |
| 15/12 | Ambiente UV próprio do projeto (`--no-workspace`), separado do `pyproject.toml` da pasta acima | o projeto precisa rodar em um clone limpo | IA, a revisar pelo time |
| 15/12 | As consultas a `/periodos` também são gravadas na bronze; a silver deve ignorá-las | manter rastreável toda resposta usada | IA, a revisar pelo time |
| 15/12 | `ingerir.py` sem parâmetros usa `--fonte todas --modo inicial` | é o comando do "Como rodar" do `spec.md` | IA, a revisar pelo time |
| 15/12 | `dim_calendario` é contínua, da primeira data dos fatos até hoje | evita buracos e datas futuras | IA, a revisar pelo time |
| 15/12 | Os testes da silver rodam no banco do `.env` e desfazem tudo (rollback), inclusive as respostas fictícias na bronze | testar o SQL real sem gravar nada | IA, a revisar pelo time |
| 15/12 | `recomendacao` é gravada em todas as linhas do mês completo; mês parcial ou sem um dos três sinais fica nulo | cumprir G12 sem recomendar com dado incompleto | IA, a revisar pelo time |
| 15/12 | Notas arredondadas em 6 casas; `motivo_exclusao` mostra só o primeiro motivo (população, faixa, crescimento, PIB per capita) | `nota_final` recalculável exatamente e motivo simples de exibir | IA, a revisar pelo time |
| 15/12 | A gold não tem chave estrangeira para a silver | `silver.atualizar()` precisa poder reconstruir a silver | IA, a revisar pelo time |
| 15/12 | O workflow tem também um gatilho manual | testar e reprocessar sem esperar a segunda-feira | IA, a revisar pelo time |
| 15/12 | O app lê `DATABASE_URL` de `st.secrets`, com o usuário `radar_leitura`, também na máquina local | o dashboard nunca usa o usuário administrador | IA, a revisar pelo time |
| 15/12 | Slides em `.pptx` (Arial), para PowerPoint e Google Slides | pedido do time | Time |
| 15/12 | A entrada na `main` é feita pelo time após a análise | o time revisa antes | Time |
| 15/12 | Capturas do app em `docs/imagens/` e slides em `apresentacao/` | pastas fora da estrutura do `agents.md`, necessárias para o README e a entrega | IA, a revisar pelo time |

## 6. Pendências

Nenhuma.
