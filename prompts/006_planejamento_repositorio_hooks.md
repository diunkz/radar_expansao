# 006 — Etapa 1: repositório Git, contexto em `docs/` e hooks que rodam em qualquer máquina

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 1 – Planejamento com IA (preparação das Etapas 3–8) |
| **Ferramenta** | Claude Code (extensão do VS Code) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `b560b43` `b9c5007` `513e1dc` `1d25c05` `aee70fa` `729cd17` `c74afb5` `e2fb27a` |

## Prompt
```text
Contexto: repositório do Radar de Expansão (Vitalis Farma, PI2 Xperiun, entrega 20/12).
Leia CLAUDE.md, agents.md, prd.md, spec.md e prompts/ antes de agir. A pasta acabou de
sair do OneDrive para C:\dev; a sessão anterior aprovou este plano, execute-o:

1. Git: git init; remote origin https://github.com/diunkz/radar_expansao.git; fetch;
   branch feat/radar-v1.2 a partir de origin/main (o remoto só tem arquivos vazios,
   os nossos prevalecem). Autor: git config user.email
   32438845+dglimads@users.noreply.github.com. Commits pequenos em Conventional
   Commits pt-BR, docs primeiro. SEM push.
2. Contexto em docs/: copie de ../2_conhecimento DESAFIO_COMPLETO, PLANO_EXECUCAO,
   PITCH_6_SLIDES; de ../4_claude-code o KICKOFF_PROMPTS; junte ../1_projeto-claude
   em docs/PROJETO_CLAUDE.md. Não duplique DATACAST_TRANSCRICAO (já em docs/negocio/)
   nem REFERENCIA_APIS (a de docs/ é a mais nova). Mapa "onde está cada contexto" no
   agents.md, resumo no CLAUDE.md e README; corrija links e a árvore do spec §13.
3. Ambiente: .venv com "py -3.14 -m venv .venv", instale requirements.txt e
   requirements-dev.txt; .vscode/settings.json usando a .venv.
4. Hooks: .claude/hooks/rodar.sh que acha um Python que funcione (.venv, py -3,
   python3, python; ignore atalhos da Store); sem Python, proteger.py bloqueia;
   caminho da máquina em RADAR_PYTHON no .claude/settings.local.json; pos_edicao.py
   usa o ruff da .venv; .gitattributes com LF para .sh. Feche a brecha de grep/sed/cp
   no .env.
5. Testes: tests/test_hooks.py (.env bloqueado, .env.example liberado, push na main
   bloqueado, launcher funcionando).
6. Troque "<nome>" por "dona do projeto oficial" em todos os arquivos, inclusive
   prompt 003. Mantenha a transcrição do Datacast.
7. Fechamento: /validar; T04 concluída em docs/TAREFAS.md sem a dependência de T03,
   com o hash; registre em prompts/006 e renumere o índice. Liste o que mudou e o
   próximo passo (T01).
Mostre um resumo do plano em 5 linhas e execute após meu ok.
```

> No item 6, o nome de uma pessoa do grupo foi trocado por `<nome>` por privacidade. O resto está como foi enviado.

### Prompt de ajuste (depois do resumo do plano)
```text
sim, execute
```

## O que a IA entregou
- **Git:** branch `feat/radar-v1.2` a partir de `origin/main`, docs antes do código, sem push.
- **Contexto:** `docs/DESAFIO_COMPLETO.md`, `PLANO_EXECUCAO.md`, `PITCH_6_SLIDES.md`, `KICKOFF_PROMPTS.md` e `PROJETO_CLAUDE.md`; mapa em `agents.md` §12, resumos no `CLAUDE.md` e no `README.md` §11, links corrigidos e árvore do `spec.md` §13 atualizada.
- **Ambiente:** `.venv` com Python 3.14.4 e todas as dependências; VS Code apontando para ela.
- **Hooks:** `rodar.sh` (novo), `proteger.py` reescrito, `pos_edicao.py` com o ruff da `.venv`, `settings.json` sem caminho de máquina.
- **Fim de linha:** `.gitattributes` com LF em `.sh` e também em `.sql`, porque o `migrar.py` vai comparar o checksum das migrations entre Windows e Linux.
- **Testes:** `tests/test_hooks.py`. `ruff check`, `ruff format --check` e `pytest` (191 testes) passaram. Com os hooks ativos na sessão, `grep` no `.env` foi bloqueado e a leitura do `.env.example` foi liberada.

## O que precisamos ajustar
- **A primeira versão do `proteger.py` não bastou.** Uma revisão independente (subagente, só leitura) achou 10 pontos. Foram corrigidos:
  - leituras do `.env` que ainda passavam: `find … | xargs grep`, `grep -rn x 2>/dev/null`, `Get-Content *`, ferramenta Grep com `glob="*"`;
  - bloqueios indevidos: `grep "a|b"`, commit com heredoc, `git push … && gh pr create --base main`;
  - `rm -r -f` e `git push` sem destino na main, que passavam;
  - testes que aceitavam o bloqueio pelo motivo errado.
- **Duas sugestões da revisão ficaram para o squad decidir**, porque mudam a configuração além do que foi pedido:
  - passar as ferramentas MCP do Supabase (`execute_sql`, `apply_migration`) pelo hook, para proteger a bronze também por esse caminho;
  - `"onFailure": "block"` no hook, para bloquear também se ele travar (segundo a revisão, exige uma versão mais nova do Claude Code).
- **Suposição errada da IA:** achou que um acento no comando derrubava o hook. O teste mostrou que não; ficou só como garantia.
- Outras correções ou rejeições: `<preencher pelo squad>`

## Aprendizado
- No Windows, existir no PATH não quer dizer que funciona: `python` e `python3` eram só atalhos da Microsoft Store. O launcher testa cada um antes de usar.
- Bloquear por lista de programas (`cat`, `head`…) sempre deixa um de fora. Bloquear tudo que cita o arquivo e liberar as poucas exceções é mais seguro, mas exige testar também o uso normal.
- `<preencher pelo squad>`
