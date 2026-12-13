# Prompts para o Claude Code — etapa por etapa

> **Atalho recomendado:** cada prompt abaixo corresponde a tarefas de `docs/TAREFAS.md`. No Claude Code, prefira `/tarefa T01`, `/tarefa T02`… (o comando lê a tarefa, o spec e segue o ciclo plano → ok → código → `/validar` → revisor). Use os textos abaixo quando quiser mais controle ou fora do Claude Code.
> Mapa: Prompt 1 = T01 · 2 = T02 · 3 = T03 · 4 = T05 · 5 = T06 · 6 = T07 · 6b = T08 · 7 = T09 · 8 = T11 · 9 = T13–T16 · 10 = T17–T18.

> Como usar: abra o terminal **na raiz do repositório** (com `prd.md`, `spec.md`, `agents.md` e `CLAUDE.md` já commitados), rode `claude` e cole **um prompt por vez**.
> Depois de cada etapa: revise o diff, rode o critério de pronto, faça o commit e rode `/registrar-prompt <etapa_assunto>`.
> Os prompts são ponto de partida: **ajuste e registre o que mudou** (isso conta na avaliação de "Uso de IA").
> Versão alinhada ao `prd.md`/`spec.md` **v1.2** (5 critérios, penalidade de diluição, 4 sinais, simulador) e à base `docs/negocio/`.

---

## Prompt 0 — Conferência do planejamento (antes de qualquer código)
```text
Leia CLAUDE.md, agents.md, prd.md, spec.md, docs/REFERENCIA_APIS.md e docs/negocio/principios_negocio.md.
Não escreva código ainda. Quero uma revisão crítica do planejamento:
1) Contradições entre prd.md e spec.md (critérios, pesos, faixas, tabelas, nomes).
2) Perguntas do PRD sem tabela gold correspondente, ou tabela gold sem pergunta.
3) Riscos técnicos que você enxerga para entregar até 20/12/2026.
4) Lista do que falta decidir (itens [DECIDIR]).
5) Algum princípio de negócio (PN-01 a PN-14) sem regra no spec ou sem tela no app?
Responda em checklist curto. Não altere nenhum arquivo.
```
**Pronto quando:** o squad decidiu os itens [DECIDIR] e atualizou `prd.md`/`spec.md`. Commit: `docs(planejamento): ajusta prd e spec apos revisao do squad`.

---

## Prompt 1 — Esqueleto do projeto + conexão (Etapa 3, preparação)
```text
Siga agents.md. Implemente a estrutura de pastas do spec.md §13 (sem lógica de negócio ainda):
- src/__init__.py e pacotes vazios com __init__.py
- src/comum/config.py: lê o .env com python-dotenv (nomes do .env.example). Função obter_alvo(alvo_cli=None) → 'dev'|'oficial' (prioridade: argumento --alvo, depois SUPABASE_ALVO, padrão 'dev'). Função url_banco(alvo) que monta postgresql+psycopg2://postgres.<REF>:<senha com urllib.parse.quote(senha, safe="")>@<HOST>:<DB_PORTA>/<DB_NOME>?sslmode=require a partir de <ALVO>_PROJECT_REF, <ALVO>_POOLER_HOST e <ALVO>_DB_PASSWORD; erro claro se faltar variável. Função descrever_alvo(alvo) que devolve "ALVO: oficial (ref ab…yz)" sem senha.
- src/comum/db.py: cria engine SQLAlchemy a partir de url_banco(alvo); funções executar_sql(sql, params=None) e ler_df(sql, params=None); helper exigir_confirmacao(alvo, confirmado) que aborta se alvo == 'oficial' e confirmado for falso.
- src/comum/log.py: logger padrão (formato com data, nível, módulo)
- src/comum/testar_conexao.py (--alvo opcional): imprime descrever_alvo e "select version()".
Siga docs/AMBIENTES.md. Nenhum ref, host ou senha no código.
Antes de codar, mostre o plano (arquivos e funções) e espere meu ok.
Critério de pronto: `python -m src.comum.testar_conexao` imprime "ALVO: dev ..." e a versão do Postgres; com --alvo oficial e o bloco OFICIAL_ vazio, dá erro claro dizendo qual variável falta.
```

---

## Prompt 2 — DDL e seeds (Etapas 3–5, banco)
```text
Siga agents.md e docs/AMBIENTES.md §2. Crie as migrations com TODO o DDL do spec.md §4 (bronze, silver, gold), 100% idempotentes (create ... if not exists / create or replace / on conflict do update / add column if not exists):
src/banco/sql/migracoes/: V001__schemas.sql (bronze, silver, gold, meta), V002__bronze.sql, V003__silver_tabelas.sql, V004__gold_tabelas.sql
src/banco/sql/repetiveis/: R11__silver_seeds.sql (dim_indicador do §4.2, dim_calendario via generate_series, lista das 27 capitais),
R12__gold_seeds.sql (gold.metodologia_ranking com os 3 perfis, os 5 critérios, pesos, filtros, o ajuste penalidade_diluicao com fator 0.10, o princípio PN-xx e as justificativas do prd.md §5 e spec §6.3, versão v1.2),
R90__permissoes_app.sql (cria o role app_leitura só se não existir, SEM senha — a senha é definida à mão em cada projeto; documente no topo do arquivo).
Crie src/banco/migrar.py: argumentos --alvo, --status, --confirmar-oficial, --forcar-repetiveis; cria meta.migracoes(arquivo, tipo, checksum sha256, aplicado_em, aplicado_por); aplica V… pendentes em ordem e R… cujo checksum mudou; uma transação por arquivo; para com erro se uma V… aplicada mudou de checksum; imprime o alvo no início; no oficial exige --confirmar-oficial.
Critério de pronto: no dev, rodar `python -m src.banco.migrar` duas vezes seguidas (a 2ª não aplica nada), `--status` mostra tudo aplicado, e eu vejo os schemas e as tabelas no Supabase.
```

---

## Prompt 3 — Cliente IBGE + gravação na bronze (Etapa 3)
```text
Siga agents.md e spec.md §3, §3.3 e §4.1. Leia docs/REFERENCIA_APIS.md (pegadinhas 2 a 11).
Implemente:
- src/ingestao/bronze.py: salvar_resposta(fonte, endpoint, parametros, url, status_http, payload, lote_id) com insert ... on conflict (url, payload_hash) do nothing; abrir_lote(origem) e fechar_lote(lote_id, status, qtd_chamadas, qtd_respostas_novas, mensagem) em bronze.log_execucao.
- src/ingestao/cliente_ibge.py: buscar_localidades(recurso), buscar_periodos(agregado), buscar_agregado(agregado, periodo, variaveis, localidades, classificacao=None). requests com timeout, retry exponencial (tenacity, 3 tentativas), pausa entre chamadas, User-Agent. Se a chamada N6[all] falhar após as tentativas, fazer fallback por UF (N6[N3[uf]]) e gravar cada UF como um registro na bronze.
- src/ingestao/catalogo.py: lista declarativa do que ingerir (agregado, variável, classificação, estratégia de lote) exatamente como no spec §3.1.
NÃO transforme o JSON: grave a resposta como veio.
Critério de pronto: um teste manual que ingere 6579/2026 e 5938/2023 e mostra 2 linhas novas em bronze.api_respostas; rodar de novo não cria linhas.
```

---

## Prompt 4 — Cliente BCB + backfill completo (Etapa 3)
```text
Siga agents.md e spec.md §3.2. Leia docs/REFERENCIA_APIS.md (pegadinhas 12 a 16).
Implemente:
- src/ingestao/cliente_bcb.py: buscar_serie(codigo, data_inicial, data_final) com datas dd/MM/aaaa obrigatórias; tratar HTTP 406 como erro com a mensagem da API.
- src/ingestao/backfill.py: abre lote 'backfill' e ingere tudo do spec §3 (localidades, 6579 e 5938 por período disponível, 4714 (93|6318|614), 9514 por UF, 7060 por ano desde 2020, BCB 432 e 10813 por ano-calendário desde 2020-01-01 até hoje). Ao final, fecha o lote com contagens.
- src/pipeline.py com --modo backfill|incremental (por enquanto só backfill chama a ingestão).
Critério de pronto: backfill completo sem erro; mostre a contagem de linhas na bronze por fonte e por agregado/série; rodar de novo não duplica.
```

---

## Prompt 5 — Silver (Etapa 4)
```text
Siga agents.md e spec.md §4.2 e §5 (regras S1 a S10).
Crie:
- src/banco/sql/repetiveis/R10__silver_views.sql: silver.vw_ibge_agregados_achatado, silver.vw_bcb_achatado e silver.vw_ultimo_periodo (spec §7).
- src/banco/sql/repetiveis/R20__fn_carregar_silver.sql: função silver.fn_carregar_silver() que carrega dim_regiao, dim_uf, dim_municipio (modo nivelado; eh_capital pela lista), fato_indicador_municipal e fato_indicador_macro com upsert, dedup pelo payload mais recente, Selic só até hoje, soma das 9 faixas 60+ do 9514, e retorna (etapa, linhas_inseridas, linhas_atualizadas, rejeitados).
- src/transformacao/executar.py que chama a função e imprime o retorno.
Explique cada CTE com um comentário curto em português.
Critério de pronto: Q1, Q2, Q3, Q8 e Q10 do spec §10 passando; mostre 3 municípios de exemplo com todos os indicadores.
```

---

## Prompt 6 — Gold + validações (Etapa 5)
```text
Siga agents.md e spec.md §4.3, §6 e §10. Pesos e filtros devem ser lidos de gold.metodologia_ranking.
Crie src/banco/sql/repetiveis/R30__fn_carregar_gold.sql com gold.fn_carregar_gold() (uma transação, truncate + insert) para indicadores_municipio (com densidade, crescimento real do PIB e alerta_diluicao), ranking_expansao (nota_base, fator_penalidade, nota_final, posicao_pesos_iguais, posicao_sem_penalidade — spec §6.2), contexto_macro (com spread farma) e momento_expansao (4 sinais, pontuação e texto_explicativo; em Cautela o texto diz "segurar o caixa").
Crie src/transformacao/validacoes.py (Pandas) com as checagens Q1–Q16 imprimindo ✅/❌ (Q15 só informa), e inclua no pipeline.
Depois rode tudo e me mostre: Top 10 nacional com as 5 notas, nota_base, alerta e nota_final; quantos do Top 10 se mantêm com pesos iguais; quantas cidades a penalidade troca no Top 10; % de elegíveis com alerta; a linha mais recente de contexto_macro e o momento_expansao.
Critério de pronto: todas as checagens ✅ e o Top 10 faz sentido para o squad (vamos revisar juntos).
```

---

## Prompt 6b — Revisão de negócio do ranking (D4, antes de aprovar o Top 5)
```text
Use o subagente analista-negocio-farma para revisar o resultado abaixo contra prd.md §5 e docs/negocio/principios_negocio.md.
<colar: Top 10 com as 5 notas, nota_base, alerta_diluicao, nota_final, posicao_sem_penalidade e posicao_pesos_iguais; % de elegíveis com alerta; momento_expansao>
Quero: veredito, achados com o princípio PN-xx, e se o fator da penalidade (0,10) deve ser mantido.
Não altere nenhum arquivo.
```
**Pronto quando:** o squad decidiu o que acatar; se mudar peso ou fator, atualizar `prd.md` → `spec.md` → seed da metodologia (nova `versao`) e registrar em `prompts/`.

---

## Prompt 7 — Incremental (Etapa 6, lado Python)
```text
Siga agents.md e spec.md §7.
Implemente src/ingestao/incremental.py: lê silver.vw_ultimo_periodo, consulta /periodos do IBGE (6579, 5938, 7060) e busca só os períodos novos; no BCB busca de ultimo_periodo até hoje. Abre lote 'incremental', grava na bronze e, no pipeline, sempre chama fn_carregar_silver e fn_carregar_gold no final.
Critério de pronto: rodar `python -m src.pipeline --modo incremental` logo após o backfill faz 0 chamadas de dados no IBGE (só /periodos) e poucas no BCB, sem duplicar nada.
```

---

## Prompt 8 — Workflow n8n (Etapa 6)
```text
Siga spec.md §11. Gere o arquivo n8n/radar_expansao_semanal.json importável no n8n com os nós descritos (Schedule segunda 06:30 America/Sao_Paulo, Postgres de lote e marcas d'água, HTTP Request de /periodos, Code que monta a lista de chamadas novas para IBGE e BCB, IF, HTTP Request com resposta em TEXTO, Postgres insert na bronze com query parameters, Postgres chamando silver.fn_carregar_silver e gold.fn_carregar_gold, fechamento do lote).
A credencial Postgres deve ser apenas referenciada por nome ("Supabase Radar"), sem segredos, ref ou host no JSON (a troca dev → oficial é editar essa credencial, docs/AMBIENTES.md §3).
Escreva também n8n/README.md com o passo a passo para importar, configurar a credencial (pooler do Supabase) e ativar.
Critério de pronto: importo o JSON no n8n, executo manualmente e todos os nós ficam verdes; tiro o print para docs/img/n8n_execucao_ok.png.
```

---

## Prompt 9 — App Streamlit (Etapa 7)
```text
Siga agents.md e spec.md §12. Crie src/app/app.py (multipágina com st.navigation ou abas) lendo SOMENTE o schema gold via st.connection(st.secrets.get("alvo", "oficial"), type="sql") (seções [connections.dev] e [connections.oficial], spec §12), com cache de 1 hora e o nome do alvo no rodapé.
Páginas: Ranking (semáforo no topo, cartões, filtros região/UF/faixa, tabela com barras de progresso das 5 notas e ⚠️ −10% quando houver diluição, Top 10 em barras, frase "por quê" do Top 5 conforme spec §12), Município, Simulador de pesos (3 perfis + sliders + chave com/sem penalidade, mostrando entradas e saídas do Top 10), Cenário econômico (4 sinais; Selic, dólar, IPCA 12m geral × farma com o spread) e Como calculamos (lida de gold.metodologia_ranking, com penalidade, datas de referência e limitações).
Linguagem para diretor de expansão: frases curtas, números formatados em pt-BR (1.234,5), sem jargão técnico.
O app não pode importar nada de src/ingestao ou src/transformacao.
Citações do Datacast só de docs/negocio/datacast_citacoes.md.
Critério de pronto: `streamlit run src/app/app.py` funciona local; alguém de fora do squad entende em 30 s quais cidades priorizar; o subagente analista-negocio-farma revisou os textos.
```

---

## Prompt 10 — Deploy, README e pitch (Etapas 7 e 8)
```text
1) Liste o passo a passo do deploy no Streamlit Community Cloud para este repo (arquivo principal src/app/app.py, secrets do alvo oficial no formato do spec §12, versão do Python), e confira se o banco oficial já recebeu migrations e backfill (docs/AMBIENTES.md §3).
2) Complete o README.md com base no que existe no repositório e nos arquivos de prompts/ (não invente resultados: use os números reais da gold que eu colar aqui: <colar Top 5 e semáforo>).
3) Revise a seção "Como eu usei IA neste projeto" usando os arquivos de prompts/ como evidência (inclua a base docs/negocio e o subagente).
4) Peça ao subagente analista-negocio-farma para revisar o README e o roteiro em docs/PITCH_6_SLIDES.md (citações só de docs/negocio/datacast_citacoes.md).
5) Rode /checar-aderencia e liste o que falta para a entrega.
```
