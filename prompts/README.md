# prompts/ — Registro do processo com IA

Exigência do desafio: salvar os **principais prompts de cada etapa**, com **o prompt**, **o que a IA entregou** e **o que precisamos ajustar**.

## Como registrar
- No Claude Code: rode `/registrar-prompt etapa_assunto` ao fim de cada etapa.
- Fora do Claude Code: copie `000_TEMPLATE.md` para `NNN_etapa_assunto.md` e preencha.
- **Copie o prompt literalmente.** O avaliador quer ver o processo real, inclusive o que deu errado.
- Nunca inclua senhas, tokens ou URLs com senha.

## Índice (atualize a cada novo arquivo)

| Nº | Etapa | Assunto | Ferramenta | Arquivo |
|---|---|---|---|---|
| 001 | 1 – Planejamento | Entendimento do desafio + kit inicial (prd, spec, agents, CLAUDE.md) | Claude (Chrome + chat) | `001_planejamento_kit_inicial.md` |
| 002 | 1 – Planejamento | Datacast: PRD/spec v1.2, decisões do squad, base `docs/negocio/` e subagente de negócio | Claude (Projeto) | `002_planejamento_datacast_negocio.md` |
| 003 | 1 – Planejamento | Ambientes dev × oficial do Supabase e migrations versionadas | Claude (Projeto) | `003_planejamento_ambientes_supabase.md` |
| 004 | 1 – Planejamento | VS Code + Claude Code: SDD leve, harness (hooks, comandos, revisores) e direção de design | Claude (Projeto) | `004_planejamento_harness_vscode.md` |
| 005 | 2 – Exploração | Notebook de exploração das APIs do IBGE e do BCB + tabela confirmado × spec | Claude Code | `005_exploracao_apis.md` |
| 006 | 1 – Planejamento | Repositório Git, contexto em `docs/`, `.venv`, launcher e testes dos hooks | Claude Code | `006_planejamento_repositorio_hooks.md` |
| 007 | 3 – Bronze | Conexão por alvo, DDL das três camadas e cliente IBGE (T01 a T03) | Claude Code | `007_bronze_conexao_ddl_cliente_ibge.md` |
| 008 | 3 – Bronze | Cliente do Banco Central e carga completa (T05) | Claude Code | `008_bronze_bcb_backfill.md` |
| 009 | 4 – Silver | Views que abrem o JSON e carga do modelo estrela (T06) | Claude Code | `009_silver_views_carga.md` |
| 010 | 5 – Gold | Indicadores, ranking, semáforo e checagens (T07) | Claude Code | `010_gold_ranking_semaforo.md` |
| 011 | 6 – n8n | Teste do n8n gravando na bronze, hook e ritmo do semáforo (T11, parte 1) | Claude Code | `011_n8n_teste_bronze_ritmo.md` |
| 012 | 6 – n8n | Workflow incremental | | |
| 013 | 7 – Streamlit | App + deploy | | |
| 014 | 8 – README | README + pitch | | |
