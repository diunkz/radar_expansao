# 004 — Etapa 1: preparar o repositório para codar em dupla no VS Code (SDD leve + harness)

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 1 – Planejamento com IA (preparação das Etapas 3–8) |
| **Ferramenta** | Claude (Projeto no claude.ai) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `b9c5007` `aee70fa` `729cd17` |

## Prompt
```text
Criado, agora quero que deixe o projeto pronto para cocarmos juntos via VS code (Claude Code) ok?

Vamos utilizar algum conceito de programação assistida por IA? Seja SDD, Harness, etc?? O que recomenda?

Não quero nada grande é só um trabalho a Pós, mais tambem não quero algo muito simples, quero causar o efeito UALLLL! Ficou lindo, e atender 100& do que foi solicitado com maestria, bom UX design, boa arquitetura e etc..
```
(Enviado com o print do projeto Supabase de testes recém-criado, região São Paulo.)

## Recomendação da IA
**SDD leve + harness enxuto.** O `prd.md` e o `spec.md` já são a spec; faltava a camada de **tarefas com critério de aceite** e um **harness** (regras, permissões, hooks, comandos, revisores e portões) que torna o trabalho com o Claude Code previsível e auditável. Ficou de fora, por ser grande demais para uma semana: TDD estrito, multiagentes autônomos e CI/CD.

## O que a IA entregou
- `docs/COMO_TRABALHAMOS.md`: método, ciclo da tarefa, passo a passo do VS Code, trabalho em dupla (branch por tarefa, Live Share, cada um no seu banco dev).
- `docs/TAREFAS.md`: backlog T01–T18 (dia, seção do spec, dependências, critério de aceite, revisor, status) e grafo para dividir a dupla.
- `docs/DESIGN_APP.md`: direção visual "Radar Vitalis" (princípios, paleta acessível, 5 páginas com um bloco "uau" cada, microcopy, checklist de qualidade, fora do escopo).
- Harness: `.claude/hooks/proteger.py` (bloqueia segredos, push na main/`--force`, `rm -rf`, escrita destrutiva na bronze; testado com 9 casos) e `pos_edicao.py` (ruff format + check no `.py` editado; testado); `settings.json` com os hooks; comandos `/tarefa` e `/validar`; subagentes `revisor-dados-sql` e `designer-ux-dataviz` (além do `analista-negocio-farma`).
- `pyproject.toml` (ruff + pytest), `requirements-dev.txt`, Streamlit ≥ 1.46, `.vscode/settings.json` e `extensions.json`, `.streamlit/config.toml` com o tema, `.gitignore` ajustado.
- Atualizados: `CLAUDE.md`, `agents.md` (§10 fluxo), `spec.md` (§2, §12, §13), `README.md`, `KICKOFF_PROMPTS.md` (mapa prompt ↔ tarefa), `PLANO_EXECUCAO.md`, `00_LEIA-ME_PRIMEIRO.md`, `/checar-aderencia`.

## O que precisamos ajustar
> `<preencher pelo squad>` — conferir: os hooks rodam no Windows (precisa do Git for Windows e de `python` no PATH); a divisão de tarefas da dupla; se o tema agrada ao abrir o app com dados fictícios (T13).

## Aprendizado
- Hooks determinísticos (bloquear segredo, formatar código) valem mais que pedir à IA "por favor não faça": a regra vira garantia.
