# agents.md — Regras da casa para a IA

> Este arquivo é o **manual de instruções** de qualquer IA que trabalhe neste repositório (Claude Code, Claude, ChatGPT, Cursor…).
> O Claude Code carrega este arquivo automaticamente via `CLAUDE.md`. Para outras IAs: **cole este arquivo no início da conversa**.
> Versão v1.5 — 13/12/2026 (alinhada ao `prd.md` e ao `spec.md` v1.7; inclui a base de negócio `docs/negocio/` e o subagente de revisão).
> Não sabe em que arquivo está uma informação? Veja o mapa no **§12**.

---

## 1. Contexto em 5 linhas

- Projeto: **Radar de Expansão** da consultoria fictícia Bússola Pública, para a **rede de farmácias Vitalis Farma** (cliente fictício).
- Pergunta central: **onde abrir as próximas 5 lojas em 2027** (cidades médias, fora das capitais) e **se é hora de expandir** (fator onde × fator quando).
- Cliente = **farmácia de proximidade** (genéricos, uso contínuo, volume de cupons): ranking com 5 critérios 30/20/20/15/15 e **penalidade de 10%** para cidades com diluição de renda. O porquê está em `docs/negocio/principios_negocio.md` (PN-01 a PN-14).
- Fontes: **APIs do IBGE e do Banco Central (SGS)**. Nada de outras fontes sem atualizar `prd.md` e `spec.md`.
- Arquitetura: **Lakehouse bronze → silver → gold no Supabase (PostgreSQL)**, orquestrado por **n8n**, exibido no **Streamlit**.
- Prazo de entrega: **20/12/2026**. Simplicidade e robustez vencem sofisticação. Código bom com decisão de negócio ruim **não serve**.

## 2. Antes de QUALQUER tarefa, a IA SEMPRE deve

1. Ler **`prd.md`** (o quê e por quê) e **`spec.md`** (como). Para códigos de API, ler **`docs/REFERENCIA_APIS.md`**.
2. Se a tarefa toca **ranking, pesos, semáforo, textos do app, README ou pitch**: ler também **`docs/negocio/principios_negocio.md`** e dizer quais princípios (PN-xx) se aplicam.
3. Dizer em 1–3 linhas **qual seção do spec** a tarefa implementa e **quais arquivos** vai criar/alterar.
4. Se a tarefa **contradiz** o `prd.md`, o `spec.md` ou um princípio de negócio: **parar e perguntar** (nunca "resolver" sozinha).

## 3. A IA SEMPRE deve

- Escrever código, comentários, nomes e mensagens em **português do Brasil** (nomes **sem acento**).
- Usar **`requests`** para chamar APIs, com `timeout=60`, **retry exponencial (até 3x)**, pausa de ~0,5 s entre chamadas e `try/except` com log claro.
- Respeitar o **lote do IBGE**: 1 período × `N6[all]`; tabela 9514 por UF; fallback por UF (spec §3.3).
- Gravar na bronze **exatamente o JSON recebido** (`jsonb`), com `fonte`, `endpoint`, `parametros`, `url`, `status_http`, `lote_id`, `ingerido_em`.
- Fazer toda escrita no banco de forma **idempotente** (`on conflict`), para que reexecutar não duplique nada.
- Ler configurações e credenciais **só de variáveis de ambiente** (`.env` via `python-dotenv`; no app, `st.secrets`). O banco é escolhido por **`SUPABASE_ALVO`** (`dev`/`oficial`) ou `--alvo`; todo script que conecta **imprime o alvo** no início (`docs/AMBIENTES.md`).
- Mudar o banco **só por migration** em `src/banco/sql/`: mudança de tabela = novo arquivo `V…`; view, função, seed e permissão ficam em `R…`. Tudo idempotente.
- Usar **SQL parametrizado** (nunca f-string/concatenação com valores).
- Ler anos de referência **do dado** (`max(ano)`), nunca fixar "2026" ou "2023" no código.
- Manter a **rastreabilidade**: toda linha de fato na silver carrega `bronze_id`.
- Rodar (ou indicar como rodar) as **checagens de qualidade** (spec §10) após mudar transformações.
- **Atualizar `spec.md` no mesmo commit** se mudar tabela, coluna, regra, endpoint ou parâmetro.
- Entregar **arquivos completos** (não trechos soltos) quando criar algo novo.
- Ao terminar uma etapa relevante, **lembrar o humano de registrar o prompt** em `prompts/` (comando `/registrar-prompt`).
- Escrever textos para o usuário final (app, README, pitch) na **língua do dinheiro**: frases curtas, número com unidade e data de referência, sem jargão ("percentil", "CAGR" ficam em "Como calculamos").
- Ler pesos, filtros e o fator da penalidade de diluição de **`gold.metodologia_ranking`** (nada fixo no código).
- Sugerir o subagente **`analista-negocio-farma`** quando sair um resultado de ranking, um texto do app ou um slide.

## 4. A IA NUNCA deve

- ❌ Apagar, truncar, atualizar ou "limpar" dados do schema **`bronze`** (só `insert`). Única exceção: `update` em `bronze.log_execucao` para fechar o lote (spec §4.1); em `api_respostas`, nunca.
- ❌ Transformar dados na ingestão (renomear chaves, converter tipos, filtrar) — isso é papel da silver.
- ❌ Colocar **chaves, senhas, URLs de banco com senha ou tokens** em código, notebooks, prompts, README ou commits. Também não deve ler o `.env`.
- ❌ Usar a chave `service_role` do Supabase no app; o app usa o usuário **`app_leitura`** (só `SELECT` na gold).
- ❌ Escrever no alvo **`oficial`** (migrar, backfill, incremental) sem o humano pedir e sem `--confirmar-oficial`. Por padrão, trabalhar no `dev`.
- ❌ Fixar `project_ref`, host do pooler ou senha em `.py`, `.sql`, notebook, export do n8n ou prompt registrado.
- ❌ Editar uma migration `V…` já aplicada (o `migrar.py` acusa checksum diferente): criar uma nova.
- ❌ Alterar o modelo de dados (tabelas, colunas, tipos, PKs) **sem atualizar o `spec.md`**.
- ❌ Mudar critérios, pesos, faixas ou a **penalidade de diluição** **sem atualizar `prd.md`, `spec.md`, `gold.metodologia_ranking` e `docs/negocio/principios_negocio.md`**.
- ❌ Pôr variável macro (Selic, IPCA, dólar) na nota da cidade (PN-07): macro vai para o semáforo.
- ❌ Citar o Datacast **entre aspas** com texto que não esteja em `docs/negocio/datacast_citacoes.md`. Fora dessa lista, é paráfrase sem aspas.
- ❌ Inventar números de mercado (participação, margem, nº de lojas de redes reais) ou resultados do ranking/semáforo: só da gold ou de fonte citada.
- ❌ Inventar códigos de agregado, variável, classificação ou série. Se precisar de um novo: validar em `/metadados` (IBGE) ou na própria API (BCB) e registrar em `docs/REFERENCIA_APIS.md`.
- ❌ Pedir ao IBGE `periodos/all` com `N6[all]` (derruba a API: HTTP 500).
- ❌ Criar tabela gold que não responda a uma pergunta do `prd.md` (ver matriz no spec §8).
- ❌ Adicionar dependências sem incluir no `requirements.txt` com justificativa no commit.
- ❌ Fazer `git push --force`, reescrever histórico ou commitar direto em `main` sem combinar com o squad.
- ❌ Dizer que algo "funciona" sem ter rodado (ou sem dizer claramente que não rodou).

## 5. Estrutura de pastas — o que vai em cada uma

| Pasta/arquivo | Conteúdo | Não colocar |
|---|---|---|
| `prd.md`, `spec.md`, `agents.md` | Planejamento (fonte da verdade) | — |
| `CLAUDE.md`, `.claude/` | Configuração do Claude Code (importa este arquivo; comandos do squad) | Segredos |
| `prompts/` | Registro dos prompts: `NNN_etapa_assunto.md` | Credenciais, dados pessoais |
| `docs/` | Enunciado, plano, backlog, referência das APIs, ambientes, design, pitch, prints (`docs/img/`). Mapa completo no §12 | Dumps de dados, cópias do mesmo documento |
| `docs/negocio/` | Base de conhecimento de negócio: princípios PN-01..14, citações e transcrição revisada do Datacast, contexto do varejo farma | Regras técnicas (vão no spec) |
| `.claude/agents/` | Subagentes do Claude Code (`analista-negocio-farma.md`) | Segredos |
| `notebooks/` | Exploração (Etapa 2) | Lógica de produção |
| `src/comum/` | `config.py` (env), `db.py` (conexão), `log.py` | Regras de negócio |
| `src/ingestao/` | Clientes das APIs, gravação na bronze, catálogo do que ingerir, backfill e incremental | Transformação |
| `src/banco/` | `migrar.py` + `sql/migracoes/V…` (DDL versionado) e `sql/repetiveis/R…` (views, funções, seeds, permissões) | Dados, senhas, refs de projeto |
| `src/transformacao/` | `executar.py`, `validacoes.py` | Chamadas às APIs |
| `src/pipeline.py` | Orquestra: ingestão → silver → gold → validações | — |
| `src/app/` | Streamlit (só lê gold) | Imports de `ingestao`/`transformacao` |
| `n8n/` | Workflow exportado (`.json`) | Credenciais |
| `tests/` | Testes `pytest` das regras (parse de valores especiais, lotes, notas, penalidade, sinais) e dos hooks (`test_hooks.py`) | — |
| `.claude/hooks/` | Hooks do Claude Code (`proteger.py`, `pos_edicao.py`) e o launcher `rodar.sh`, que acha o Python | Segredos, caminho da máquina (vai em `RADAR_PYTHON`, no `.claude/settings.local.json`) |
| `.vscode/` | `settings.json` e `extensions.json` compartilhados | Configuração pessoal |

## 6. Convenções de nomes

| Item | Padrão | Exemplos |
|---|---|---|
| Schemas | camada | `bronze`, `silver`, `gold` |
| Tabelas silver | `dim_<entidade>`, `fato_<assunto>` | `dim_municipio`, `fato_indicador_municipal` |
| Tabelas gold | nome do propósito (exigidos pelo desafio) | `indicadores_municipio`, `ranking_expansao`, `contexto_macro`, `momento_expansao`, `metodologia_ranking` |
| Views | `vw_<assunto>` | `silver.vw_ibge_agregados_achatado` |
| Funções SQL | `fn_<verbo>_<objeto>` | `silver.fn_carregar_silver()` |
| Colunas | `snake_case`, sem acento, sem abreviação obscura | `municipio_id`, `pib_per_capita_reais` |
| Chaves | `<entidade>_id` | `uf_id`, `indicador_id` |
| Booleanos | `eh_<algo>` ou adjetivo | `eh_capital`, `elegivel` |
| Datas / timestamps | `data`, `data_<algo>` / `<verbo>_em` | `data_referencia`, `ingerido_em` |
| Unidades no nome | quando ajuda | `pib_mil_reais`, `cresc_pop_aa_pct`, `selic_var_12m_pp` |
| `indicador_id` | `snake_case` descritivo | `populacao_estimada`, `ipca_farma_12m` |
| Arquivos Python | `snake_case.py` | `cliente_ibge.py` |
| Funções Python | verbo no infinitivo | `buscar_periodos()`, `salvar_resposta()`, `carregar_silver()` |
| Constantes | `MAIUSCULAS` | `TIMEOUT_SEGUNDOS = 60` |
| Migrations SQL | `VNNN__<assunto>.sql` (versionada) / `RNN__<assunto>.sql` (repetível) | `V004__gold_tabelas.sql`, `R20__fn_carregar_silver.sql` |
| Prompts | `NNN_<etapa>_<assunto>.md` | `004_bronze_cliente_ibge.md` |

## 7. Padrão de commits (Conventional Commits em pt-BR)

```
<tipo>(<escopo>): <resumo no imperativo, minúsculo, até 72 caracteres>

[corpo opcional: o que mudou e por quê]
[IA: Claude Code — prompts/NNN_....md]   ← quando a IA ajudou
```
- **Tipos**: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`.
- **Escopos**: `planejamento`, `ingestao`, `bronze`, `silver`, `gold`, `n8n`, `app`, `infra`, `prompts`.
- Exemplos:
  - `docs(planejamento): adiciona prd, spec e agents iniciais`
  - `feat(ingestao): cliente ibge com lote por periodo e fallback por uf`
  - `feat(silver): achata json do ibge e carrega fato_indicador_municipal`
  - `fix(gold): usa populacao do mesmo ano do pib no per capita`
  - `docs(prompts): registra prompt 010 da camada gold`
- **Commits pequenos e frequentes** (um por passo lógico). Nunca um único "projeto final".
- Branches: `feat/<etapa>-<assunto>` (ex.: `feat/bronze-cliente-ibge`), PR com revisão de outra pessoa do squad.

## 8. Definição de pronto (para qualquer tarefa)

- [ ] Implementa uma tarefa de `docs/TAREFAS.md` e o que o `spec.md` descreve (ou o `spec.md` foi atualizado junto); critério de aceite provado com saída real.
- [ ] `/validar` sem ❌ (ruff + pytest + checagens da etapa).
- [ ] Roda localmente sem erro; reexecutar não duplica dados.
- [ ] Sem segredos no diff (`git diff` revisado).
- [ ] Checagens de qualidade relevantes passam.
- [ ] Se mexeu em ranking, semáforo, textos do app ou pitch: revisão do `analista-negocio-farma` sem violação de princípio (ou violação discutida e registrada).
- [ ] Prompt registrado em `prompts/` com "o que ajustamos".
- [ ] Commit no padrão acima.

## 9. Como pedir ajuda à IA (modelo de prompt do squad)

```
Contexto: leia prd.md, spec.md (seção X) e agents.md.
Tarefa: <o que fazer, em 1–3 frases>.
Arquivos: <criar/alterar>.
Critério de pronto: <como vamos saber que funcionou — comando a rodar, contagem esperada>.
Restrições: siga agents.md; não altere o modelo sem atualizar o spec.
```

## 10. Fluxo de trabalho (SDD leve + harness)

- **Fonte da verdade, nesta ordem:** `prd.md` → `spec.md` → `docs/TAREFAS.md` (tarefas com critério de aceite) → código. Código que não aponta para uma tarefa e uma seção do spec não entra.
- **Ciclo:** `/tarefa Tnn` → plano → ok do humano → código → `/validar` → revisor (subagente) → commit → `/registrar-prompt`. Detalhes em `docs/COMO_TRABALHAMOS.md`.
- **Portões:** `ruff` (formatação e lint, aplicado pelo hook a cada edição), `pytest` (regras críticas: parse, lotes, percentil, penalidade, sinais) e checagens Q1–Q17.
- **App:** visual e textos seguem `docs/DESIGN_APP.md`.

## 11. Conhecimento de negócio (Datacast) — como usar

| Situação | O que fazer |
|---|---|
| Vai implementar ranking, penalidade, semáforo ou frase "por quê" | Ler `docs/negocio/principios_negocio.md` e citar os PN-xx no plano |
| Saiu o primeiro Top 10 / mudou peso ou fator | Chamar o subagente `analista-negocio-farma` com o Top 10, as notas e os alertas |
| Escrevendo README, texto do app ou slide | Citações só de `docs/negocio/datacast_citacoes.md`; pedir revisão ao subagente |
| Dúvida sobre o que o áudio disse | Ler o trecho em `docs/negocio/datacast_transcricao.md` (transcrição automática: confirmar no áudio antes de citar) |
| Antes de abrir PR | `/checar-aderencia` (inclui os princípios de negócio) |

O subagente **só lê e opina**; quem decide é o squad, e decisão nova entra primeiro no `prd.md`.

## 12. Onde está cada contexto (mapa)

Cada assunto tem **um** arquivo. Se dois discordarem, vale a ordem do §10; sobre o que é exigido na entrega, manda o `docs/DESAFIO_COMPLETO.md`.

| Preciso saber… | Arquivo | Quando ler |
|---|---|---|
| O que o desafio exige, como avalia, erros comuns | `docs/DESAFIO_COMPLETO.md` | Dúvida de escopo ou de entrega; antes de entregar |
| Cliente, perguntas P1–P13, critérios, pesos, semáforo | `prd.md` | Toda tarefa |
| Arquitetura, endpoints, DDL, regras, n8n, app, decisões D-xx | `spec.md` | Toda tarefa (a seção indicada em `docs/TAREFAS.md`) |
| Qual é a próxima tarefa e o critério de aceite | `docs/TAREFAS.md` | Início e fim de cada tarefa |
| Cronograma, papéis, checklist de entrega, plano B | `docs/PLANO_EXECUCAO.md` | Início do dia; atraso; véspera da entrega |
| Método, VS Code, hooks, trabalho em dupla | `docs/COMO_TRABALHAMOS.md` | Primeira vez no repositório; problema com hook |
| Prompts prontos por etapa | `docs/KICKOFF_PROMPTS.md` | Quando `/tarefa Tnn` não bastar |
| Códigos e pegadinhas das APIs do IBGE e do BCB | `docs/REFERENCIA_APIS.md` | Qualquer código que chame ou leia as APIs |
| Respostas reais das APIs (JSON, valores especiais, erros) | `notebooks/01_exploracao_apis.ipynb` | Conferir o formato antes de codar (tem saídas longas: procure a seção) |
| Bancos dev × oficial, `.env`, migrations, troca no D5 | `docs/AMBIENTES.md` | Conexão, migration, n8n, deploy |
| Visual, gráficos e microcopy do app | `docs/DESIGN_APP.md` | Tarefas do app |
| Princípios de negócio PN-01 a PN-14 | `docs/negocio/principios_negocio.md` | Ranking, semáforo, textos, pitch |
| Frases do Datacast que podem ir entre aspas | `docs/negocio/datacast_citacoes.md` | README, app, pitch |
| Transcrição inteira do Datacast | `docs/negocio/datacast_transcricao.md` | Só para o contexto de uma frase (arquivo longo) |
| Como a farmácia de proximidade ganha dinheiro | `docs/negocio/contexto_varejo_farma.md` | Justificar critério ou sinal |
| Roteiro da apresentação | `docs/PITCH_6_SLIDES.md` | T18 |
| Nome, descrição e instruções do Projeto no claude.ai | `docs/PROJETO_CLAUDE.md` | Ao criar ou sincronizar o Projeto |
| O que já foi feito com IA e o que ajustamos | `prompts/README.md` (índice) | Retomar o trabalho; escrever o README |
