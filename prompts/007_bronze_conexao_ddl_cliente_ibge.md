# 007 — Etapa 3: conexão, DDL das três camadas e cliente IBGE (T01 a T03)

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 3 — Bronze (com a DDL da silver e da gold, que sai na mesma tarefa) |
| **Ferramenta** | Claude Code (extensão do VS Code) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `e3fb3de` · T01 `daf516a` `9d23cfd` · T02 `3393a8b` `c2f169c` `419084f` · T03 `2e7ea0f` `5160c60` |

## Prompt
```text
Decisões: 1) sim, inclua o MCP do Supabase no settings.json e no proteger.py
(bloquear delete/drop/truncate na bronze) antes da T02. 2) hook travado: só
documente o limite, sem atualizar nada agora. Os <preencher pelo squad> eu
completo depois.

O .env já está preenchido (bloco DEV_). Execute em sequência, uma por vez, com
/tarefa: T01, T02 e T03. Para cada uma: plano curto, espere meu ok, implemente,
/validar, commit na feat/radar-v1.2 e marque em TAREFAS.md. Se algo falhar, pare
e explique. Ao final da T03, mostre o resumo e o comando de push, sem fazer push.
```

### Prompts de ajuste (o "ok" de cada plano)
T01:
```text
Sim
```
T02:
```text
Sim, implemente a T02 com silver.vw_capitais e aplique no dev.
Ao final, siga direto para o plano da T03.
```
T03:
```text
Sim, implemente a T03 com os dois ajustes e grave no dev.
Ao final, mostre o resumo das T01–T03 e o comando de push (sem fazer push).
```
Fechamento:
```text
Corrija o 419084f num commit novo: 000_TEMPLATE volta a ter <preencher pelo squad>;
prompts 001 a 004 voltam a "Diego Lima". Alinhe o agents.md com a exceção da bronze
(fechar log_execucao). Rode /registrar-prompt para o 007 (T01 a T03). Depois faça o
push da feat/radar-v1.2 e abra um PR em rascunho para a main com o gh, resumindo as
tarefas, como testar e o que vem a seguir. Não faça merge.
```

## O que a IA entregou

**Antes da T02 — hook.** `settings.json` e `proteger.py` passam a cobrir o MCP do Supabase. Um `delete` na bronze por esse caminho foi bloqueado ao vivo.

**T01 — conexão por alvo.**
- Arquivos: `src/comum/` (`config.py`, `db.py`, `cli.py`, `log.py`, `testar_conexao.py`) e `tests/test_config.py`.
- `python -m src.comum.testar_conexao`: `ALVO: dev`, PostgreSQL 17.12. Com `--alvo oficial` e o bloco vazio: erro claro com as três variáveis que faltam.

**T02 — migrations.**
- Arquivos: `src/banco/migrar.py`, `V001` a `V004`, `R11`, `R12`, `R90`, `src/transformacao/validacoes.py` (Q5) e os testes.
- `python -m src.banco.migrar`: 7 arquivos aplicados no dev; na segunda execução, "Nada a aplicar". Numa cópia com a `V001` alterada: "Checksum diferente".
- Q5 ok: os três perfis somam 1,00 e a penalidade é 0,10.

**T03 — cliente IBGE e bronze.**
- Arquivos: `src/ingestao/` (`requisicao.py`, `cliente_ibge.py`, `catalogo.py`, `bronze.py`, `backfill.py`) e `tests/test_ingestao.py`.
- `python -m src.ingestao.backfill --agregado … --periodo …` no dev:

| Agregado / período | Municípios | 1ª execução | 2ª execução |
|---|---|---|---|
| 6579 / 2026 (população) | 5.571 | 1 linha nova | 0 |
| 5938 / 2023 (PIB) | 5.570 | 1 linha nova | 0 |
| 4714 / 2022 (Censo) | 5.570 | 1 linha nova | 0 |

**Portões no fim da T03:** `ruff check`, `ruff format --check` e `pytest` (290 testes) passaram; `migrar --status` sem pendência.

## O que precisamos ajustar
Cada tarefa passou pelo subagente `revisor-dados-sql` antes do commit. As três saíram com ajustes, já aplicados:
- **T01:** um host colado errado dava traceback, e mensagens de erro podiam mostrar o host. Agora há validação e os segredos são mascarados. Também trocamos `quote_plus` por `quote`: o primeiro transformava espaço em `+` dentro da senha.
- **T02:** a Q5 quebrava com fator nulo. O spec mandava truncar a `metodologia_ranking` na carga da gold, o que apagaria os pesos; o texto foi corrigido.
- **T03:**
  - `--periodo all` era aceito e virava 27 cargas pesadas;
  - um JSON de erro com HTTP 200 entraria na bronze, de onde não pode sair;
  - uma falha ao fechar o lote escondia o erro original.

**Erro de processo da IA:** o commit `419084f` (marca a T02) levou junto mudanças em `prompts/` que não eram da tarefa. A IA só percebeu na T03. Foi corrigido em commit novo, e os commits seguintes passaram a listar os arquivos pelo nome.

**Ficou para depois:**
- T05: uma UF que falha na 9514 não pode impedir as outras, e a silver não pode carregar período incompleto.
- T06: aceitar município sem PIB ou sem Censo; registrar que a bronze não percebe um valor do IBGE que muda e depois volta ao anterior.

Outras correções ou rejeições do squad: `<preencher pelo squad>`

## Aprendizado
- Pedir plano e "ok" por tarefa fez as dúvidas do spec aparecerem antes do código (ex.: onde guardar a lista de capitais).
- Na bronze, que não aceita apagar, a checagem tem que vir antes da gravação.
- `<preencher pelo squad>`
