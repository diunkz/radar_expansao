---
description: Confere se o repositório está aderente ao PRD, ao spec, ao agents.md e aos princípios de negócio antes de abrir PR ou entregar
argument-hint: "[opcional: pasta, arquivo ou etapa a focar]"
---

Faça uma checagem de aderência do repositório. Foco opcional: $ARGUMENTS

Não altere nenhum arquivo. Leia `prd.md`, `spec.md`, `agents.md` e `docs/negocio/principios_negocio.md`, e depois o código relevante.

Responda em checklist com ✅ / ⚠️ / ❌ e o arquivo:linha de cada problema:

**1. Planejamento ↔ código**
- Tabelas, colunas e funções do `spec.md` §4 e §6 existem nas migrations de `src/banco/sql/` com os mesmos nomes; toda migration é idempotente; nenhuma `V…` foi editada depois de aplicada (`python -m src.banco.migrar --status`).
- Pesos (30/20/20/15/15), perfis (proximidade, pesos_iguais, premium), filtros e **penalidade de diluição (fator 0,10)** iguais em `prd.md` §5, `spec.md` §6.3 e no seed de `gold.metodologia_ranking`; `versao` = a do PRD.
- Nada de peso, fator ou ano fixo no código (lidos da metodologia e do dado).
- Toda tabela gold responde a uma pergunta do PRD (matriz do `spec.md` §8) e toda pergunta P1–P13 tem tabela e tela.

**2. Regras da casa (agents.md)**
- Bronze só com insert e JSON íntegro; escrita idempotente; SQL parametrizado; `bronze_id` em todo fato da silver.
- Nenhum segredo no diff ou no histórico (`git log -p | grep -iE "senha|password|secret|token"`); `.env` e `secrets.toml` no `.gitignore`; nenhum `project_ref`, host do pooler ou senha fixo em `.py`, `.sql`, notebook ou `n8n/*.json` (troca dev → oficial só por variável, `docs/AMBIENTES.md`).
- App lê só a gold com `app_leitura`; não importa `src/ingestao` nem `src/transformacao`.

**3. Negócio (delegar ao subagente `analista-negocio-farma`)**
Peça ao subagente para revisar: o Top 10 atual (se houver saída), as frases "por quê", o texto do semáforo, o README e o roteiro do pitch. Traga o veredito e os achados dele.
- Citações do Datacast entre aspas só se estiverem em `docs/negocio/datacast_citacoes.md`.

**4. Processo (SDD + harness)**
- Cada tarefa ✅ em `docs/TAREFAS.md` tem commit e prompt registrado; nenhuma pasta de código sem tarefa correspondente.
- `ruff check .` e `pytest -q` passam. Peça ao subagente `designer-ux-dataviz` a revisão do app contra `docs/DESIGN_APP.md`.

**5. Entrega (`docs/DESAFIO_COMPLETO.md` §6)**
- `prompts/` com 1 prompt por etapa e índice atualizado; README com link do app, prints e "Como eu usei IA"; n8n exportado e print verde; checagens Q1–Q15 rodadas.

Termine com **"O que falta para entregar"** em no máximo 7 itens, do mais crítico para o menos.
