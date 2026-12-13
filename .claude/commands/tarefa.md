---
description: Executa uma tarefa do backlog (docs/TAREFAS.md) no fluxo SDD - plano, ok do humano, código, validação e revisão
argument-hint: "<ID da tarefa, ex.: T07>"
---

Vamos trabalhar na tarefa **$ARGUMENTS** de `docs/TAREFAS.md`, seguindo `docs/COMO_TRABALHAMOS.md` §2.

**Fase 1 — Entender (não escreva código ainda)**
1. Leia a linha da tarefa em `docs/TAREFAS.md`. Confira se as dependências estão ✅; se não estiverem, pare e avise.
2. Leia as seções do `spec.md` indicadas, o `agents.md` e, se a tarefa tocar ranking, semáforo, textos ou app, `docs/negocio/principios_negocio.md` e `docs/DESIGN_APP.md`.
3. Confira o alvo do banco: o trabalho é no **dev**, salvo pedido explícito.

**Fase 2 — Plano (espere meu "ok")**
Responda em no máximo 15 linhas:
- Seção do spec e princípios (PN-xx) que se aplicam.
- Arquivos que vai criar/alterar e funções principais.
- Como vai provar o **critério de aceite** (comando e resultado esperado).
- Testes `pytest` que vai escrever.
- Dúvidas ou contradições com o spec (se houver, pare aqui).

**Fase 3 — Implementar (depois do ok)**
- Um passo lógico por vez; arquivos completos; siga `agents.md`.
- Se mudar tabela, coluna, regra ou peso: atualize `spec.md`/`prd.md` junto.

**Fase 4 — Provar**
- Rode `/validar` e mostre o resultado real (não diga que funciona sem rodar).
- Chame o revisor indicado na coluna "Revisor" (`revisor-dados-sql`, `designer-ux-dataviz`, `analista-negocio-farma`) e traga o veredito.

**Fase 5 — Fechar**
- Sugira a mensagem de commit (agents.md §7) e a branch `feat/$ARGUMENTS-<assunto>`. Não faça push.
- Marque a tarefa como 🟨/✅ em `docs/TAREFAS.md` (com o hash depois do commit).
- Lembre de rodar `/registrar-prompt`.
