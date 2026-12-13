# 003 — Etapa 1: ambientes dev × oficial do Supabase e migrations versionadas

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 1 – Planejamento com IA (preparação da Etapa 3) |
| **Ferramenta** | Claude (Projeto no claude.ai) |
| **Quem conduziu** | Diego Lima |
| **Commits relacionados** | `<preencher após o commit>` |

## Contexto
O grupo tem um Supabase oficial (criado pela dona do projeto oficial, região São Paulo, plano Free). O Diego criou um Supabase próprio para testes e quer trocar para o oficial sem mexer em código.

## Prompt
```text
Vou criar um agora, mais quero que deixe fácil a troca de projeto do supa para o da dona do projeto oficial ok?
```
(Enviado com um print da tela "Create a new project" do Supabase.)

> O nome de uma pessoa do grupo foi trocado por "dona do projeto oficial" por privacidade. O resto do prompt está como foi enviado.

## O que a IA entregou
- Ajustes na tela de criação: região São Paulo (igual ao oficial), desmarcar "Grant API access to new tables automatically", senha fora do repositório.
- `docs/AMBIENTES.md` (novo): alvos `dev`/`oficial`, onde cada peça lê a conexão (Python, migrations, n8n, Streamlit), formato do `.env` e do `secrets.toml`, migrations `V…`/`R…` com checksum em `meta.migracoes`, passo a passo de 8 itens para trocar para o oficial e checklist de segurança.
- `.env.example` com `SUPABASE_ALVO` e blocos `DEV_`/`OFICIAL_` (ref, host do pooler, senha; a URL é montada no `config.py`, que codifica a senha).
- `spec.md`: stack, credencial única do n8n, secrets do Streamlit por alvo, estrutura `src/banco/`, "Como rodar", decisão **D-16**.
- `agents.md`, `CLAUDE.md`, `.claude/settings.json` (comandos no oficial pedem confirmação), `/checar-aderencia`, `README.md` (resumo da troca), `KICKOFF_PROMPTS.md` (Prompts 1, 2, 5, 6, 8, 9, 10), `PLANO_EXECUCAO.md` (troca no D5), `00_LEIA-ME_PRIMEIRO.md`, `.gitignore`.

## O que precisamos ajustar
> `<preencher pelo squad>` — conferir: a dona do projeto oficial passa ref, host e senha por canal privado; quem tem permissão de escrever no oficial; se o n8n vai apontar para o oficial desde o D2 ou só no D5.

## Aprendizado
- Separar o alvo do banco do código desde o primeiro commit evita "achar e trocar" strings de conexão na véspera da entrega.
