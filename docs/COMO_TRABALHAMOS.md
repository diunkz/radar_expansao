# Como trabalhamos: SDD leve + harness do Claude Code

> Projeto de pós, prazo de 1 semana: **método suficiente para o avaliador ver processo, e nada além disso.**

## 1. O método em 3 linhas
1. **SDD leve (Spec-Driven Development):** a spec manda. `prd.md` (o quê e por quê) → `spec.md` (como) → `docs/TAREFAS.md` (tarefas pequenas, cada uma com seção do spec e **critério de aceite**). A IA implementa **uma tarefa por vez**, a partir da spec, e não "do zero".
2. **Harness:** o ambiente em volta da IA que deixa o resultado previsível: regras (`CLAUDE.md` + `agents.md`), permissões e **hooks** (`.claude/settings.json`), comandos de etapa (`/tarefa`, `/validar`, `/checar-aderencia`, `/registrar-prompt`), **subagentes revisores** (negócio, dados/SQL, UX) e **portões** automáticos (ruff, pytest, checagens Q1–Q16).
3. **Humano no comando:** a IA propõe o plano, o humano aprova, a IA implementa, os portões validam, um revisor independente opina, o humano faz o commit.

**Por que isso e não outra coisa:** a avaliação pesa *Planejamento* e *Uso de IA* tanto quanto o código. SDD deixa rastro (docs antes do código, tarefa ↔ spec ↔ commit ↔ prompt). O harness evita os "erros comuns" do enunciado (segredo no Git, transformar na ingestão, copiar da IA sem revisar) por regra, e não por memória. Ficou de fora, por ser grande demais para 1 semana: TDD estrito em tudo, multiagentes autônomos, CI/CD completo.

## 2. O ciclo de uma tarefa (≈ 30–90 min)

```
/tarefa T07 ──► plano (arquivos, funções, PN-xx) ──► humano dá ok
     │
     ▼
implementa (hook formata o .py a cada edição; hook bloqueia .env e escrita no oficial)
     │
     ▼
/validar  (ruff + pytest + checagens da etapa)  ── ❌ ──► corrige
     │ ✅
     ▼
revisor independente: revisor-dados-sql | designer-ux-dataviz | analista-negocio-farma
     │
     ▼
humano revisa o diff ──► commit (agents.md §7) ──► /registrar-prompt ──► marca a tarefa ✅ em TAREFAS.md
```

## 3. Abrir no VS Code (primeira vez, ~15 min)

**Pré-requisitos:** VS Code, Git, Python 3.11+, conta Claude com acesso ao Claude Code e **Git for Windows** (no Windows, os hooks rodam no Git Bash).

1. **Repositório:** clone o repositório do grupo numa pasta fora do OneDrive/Google Drive (ex.: `C:\dev`): a sincronização atrapalha o Git e a `.venv`. Confira que vieram as pastas ocultas: `ls -la` deve mostrar `.claude/`, `.vscode/`, `.streamlit/`, `.env.example`, `.gitignore`.
2. **Abrir:** `code .` na raiz. Aceite **"Install recommended extensions"** (Python, Ruff, Claude Code, Mermaid, SQLTools + driver Postgres, Live Share, GitLens).
3. **Ambiente Python:**
   ```bash
   python -m venv .venv              # Windows: py -3.14 -m venv .venv (`python` pode ser só o atalho da Microsoft Store)
   .venv\Scripts\activate            # Windows (PowerShell: .venv\Scripts\Activate.ps1)
   source .venv/bin/activate         # Linux/Mac
   pip install -r requirements.txt -r requirements-dev.txt
   ```
   No VS Code: *Python: Select Interpreter* → `.venv`.
4. **Banco:** `cp .env.example .env` e preencha **só o bloco `DEV_`** com o seu projeto (ref, host do *Session pooler* copiado de *Connect*, senha). `SUPABASE_ALVO=dev`. Guia: `docs/AMBIENTES.md`.
5. **Claude Code:** a extensão **Claude Code** do VS Code já traz o Claude Code; abra pelo ícone dela (ou instale a CLI pelo instalador oficial descrito em code.claude.com/docs e rode `claude` no terminal integrado). Faça login e, na primeira vez, aceite as configurações do projeto (`.claude/settings.json`). Rode `/hooks` para conferir que os 2 hooks do projeto aparecem. Eles acham a `.venv` sozinhos, mesmo desativada. Se o seu Python ficar em outro lugar, crie `.claude/settings.local.json` (fora do Git) com `{"env": {"RADAR_PYTHON": "C:/caminho/python.exe"}}`.
6. **Teste do harness:** peça "leia o .env". O pedido deve ser **bloqueado**. Confira também com `pytest tests/test_hooks.py`. Depois rode `/tarefa T01`.

## 4. Codar em dupla
- **Uma tarefa = uma branch = um PR:** `feat/T07-gold-ranking`. Quem não escreveu revisa o PR (o avaliador olha o histórico).
- **Pareamento ao vivo:** Live Share no VS Code. Quem "dirige" roda o Claude Code; o outro lê o plano antes do "ok" e revisa o diff.
- **Paralelo sem conflito:** divida pelo grafo de `TAREFAS.md` (ex.: um faz ingestão T03–T05 enquanto o outro faz n8n T11 e o app com dados fictícios T13).
- **Banco:** cada um no **seu** `dev`. O `oficial` só recebe escrita na troca do D5, por uma pessoa (`docs/AMBIENTES.md` §3).
- **Conflito em doc** (`prd.md`/`spec.md`): quem muda a regra muda o doc **no mesmo PR** e avisa no grupo.

## 5. O que o harness faz por você
| Peça | Onde | O que garante |
|---|---|---|
| Regras | `CLAUDE.md` → `agents.md` | Convenções, sempre/nunca, definição de pronto |
| Permissões | `.claude/settings.json` (`deny`/`ask`/`allow`) | Não lê segredos; pede confirmação para tocar o banco oficial; não faz `push --force` |
| Hook **antes** de usar ferramenta | `.claude/hooks/proteger.py` | Bloqueia ler/editar `.env`/`secrets.toml`, `git push` para `main`, `rm -rf`, apagar ou alterar a bronze com `delete/update/truncate/drop`, no terminal, no MCP do Supabase (`execute_sql`, `apply_migration`) e no MCP do n8n. A exceção é o `update` em `bronze.log_execucao`, que fecha o lote. No n8n, ele confere o que a IA cria ou muda, não o que um workflow já salvo faz ao rodar; um workflow que cita a bronze e usa a operação `update` ou `delete` em qualquer nó é bloqueado inteiro, então escreva esse passo em SQL. A regra do `.env` vale para **qualquer comando que possa abrir** o `.env` (`grep`, `sed`, `cp`, `python -c`…) e para busca ampla na raiz (`grep -r`, `find … \| xargs`). `ls`, `test -f` e mensagem de commit passam. É barreira contra descuido, não um cofre |
| Launcher dos hooks | `.claude/hooks/rodar.sh` | Acha um Python que funcione (`RADAR_PYTHON`, `.venv`, `py -3`, `python3`, `python`). Sem nenhum, o `proteger.py` **bloqueia tudo**: crie a `.venv` num terminal fora do Claude Code. **Limite conhecido:** se o hook travar e passar do tempo (10 s), a ação **segue sem bloqueio**. No uso normal ele leva menos de 1 s; se as ações ficarem lentas, confira o `RADAR_PYTHON` |
| Hook **depois** de editar | `.claude/hooks/pos_edicao.py` | `ruff format` + `ruff check --fix` no `.py` editado; avisa a IA se sobrar erro |
| Comandos | `.claude/commands/` | `/tarefa`, `/validar`, `/checar-aderencia`, `/registrar-prompt` |
| Revisores | `.claude/agents/` | `analista-negocio-farma`, `revisor-dados-sql`, `designer-ux-dataviz` (só leitura, contexto separado) |
| Portões | `pytest`, `ruff`, `python -m src.transformacao.validacoes` | Nada é "pronto" sem passar |
