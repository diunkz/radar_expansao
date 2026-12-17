# Etapa 0 · registro de uso de IA

**Data:** 15/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

---

## Prompt 1 · Validar o MCP do Supabase

**Prompt**
> Leia o agents.md. Valide o MCP do Supabase só com consultas de leitura: confirme o projeto conectado, rode um select version() e liste os schemas. Não crie nem altere nada.

**O que a IA entregou**
- Não validou: as ferramentas do MCP não estavam carregadas, porque a conversa começou na pasta acima de `radar_expansao`.
- Encontrou o `.mcp.json` e `claude mcp list` mostrou o servidor conectado.

**O que foi ajustado**
- Nada. O MCP segue sem validação.

---

## Prompt 2 · Conferir se está tudo pronto

**Prompt**
> Temos tudo ok para iniciarmos as etapas?

**O que a IA entregou**
- Conferiu ferramentas, git, `.env` e a conexão pelo `DATABASE_URL`, em modo somente leitura.
- Apontou que a pasta acima tem outro `pyproject.toml` e propôs um ambiente separado.

**O que foi ajustado**
- Nada.

---

## Prompt 3 · Executar a Etapa 0

**Prompt**
> Pode seguir

**O que a IA entregou**
- `pyproject.toml`, `uv.lock`, `.python-version`, `requirements.txt` e `src/transformacao/aplicar_sql.py`.
- `.gitignore` e `.env.example` já atendiam ao spec e não mudaram.
- Critérios de aceite: `uv sync` sem erro; `--query "select 1"` respondeu pelo Supabase; `git status` sem `.env` nem `.venv/`.

**O que foi ajustado**
- Nada até o momento. Não testado em Windows.
