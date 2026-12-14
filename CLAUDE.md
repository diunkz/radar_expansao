# CLAUDE.md — Radar de Expansão (Farmácia)

Este arquivo é lido automaticamente pelo Claude Code ao abrir o repositório.

## Regras da casa (obrigatório)
@agents.md

## Documentos de referência (ler antes de cada tarefa, conforme agents.md §2)
- `prd.md` — cliente, perguntas de negócio, critérios e pesos do ranking
- `spec.md` — arquitetura, endpoints, DDL, regras de transformação, n8n, app, decisões
- `docs/REFERENCIA_APIS.md` — códigos e pegadinhas das APIs, testados em 13/12/2026
- `docs/negocio/principios_negocio.md` — princípios de negócio PN-01 a PN-14 (ler quando a tarefa tocar ranking, semáforo, textos do app ou pitch)
- `docs/TAREFAS.md` — próxima tarefa e critério de aceite · `docs/DESAFIO_COMPLETO.md` — o que a entrega exige · `docs/PLANO_EXECUCAO.md` — cronograma e checklist
- **Mapa completo, com quando ler cada arquivo: `agents.md` §12.** Leia só o que a tarefa pede
- `docs/negocio/` — citações conferidas e transcrição revisada do Datacast (**não** carregar a transcrição inteira sem necessidade)

## Como trabalhamos com você (SDD leve + harness — `docs/COMO_TRABALHAMOS.md`)
0. **Trabalhe por tarefa** de `docs/TAREFAS.md` (`/tarefa T07`): cada tarefa aponta a seção do spec e o critério de aceite. Fora do backlog, pergunte antes.
1. **Planeje antes de codar**: proponha o plano (arquivos, funções, como provar o aceite) e espere o "ok" do humano. Use o modo de planejamento quando a tarefa tocar mais de um arquivo.
2. **Um passo lógico por vez**, com commit no padrão do `agents.md` §7.
3. **Rode o que escreveu** (ou diga claramente que não rodou e por quê). Portões: `/validar` (ruff + pytest + checagens). O hook de pós-edição já formata o `.py`; se ele devolver erro do ruff, corrija antes de seguir.
4. **Toda tarefa concluída atualiza o `README.md`** antes do commit que a marca como pronta: respostas das perguntas P1–P13 com números da gold (e a data), o que saiu de "pendente", comandos que passaram a funcionar. Número do README que não bate com a gold é erro.
   Ao final de cada etapa, **sugira `/registrar-prompt`** para documentar o processo em `prompts/`.
5. Use `/checar-aderencia` antes de abrir PR.
6. **Revisores (subagentes, só leitura)** ao fim de cada tarefa, conforme a coluna "Revisor" do backlog: `revisor-dados-sql` (SQL, ingestão, silver/gold, n8n), `designer-ux-dataviz` (app, gráficos, textos; segue `docs/DESIGN_APP.md`), `analista-negocio-farma` (ranking, semáforo, pitch). Eles não escrevem código: aplique você o que o humano aprovar.
7. **Hooks** bloqueiam ler/editar segredos, `push` na main/`--force`, `rm -rf` e escrita destrutiva na bronze. Se um hook bloquear, não tente contornar: explique e pergunte. Mudou um hook? Rode `pytest tests/test_hooks.py`.

## Comandos do projeto
```bash
# ambiente
python -m venv .venv              # Windows: py -3.14 -m venv .venv
.venv\Scripts\activate            # Windows (PowerShell: .venv\Scripts\Activate.ps1)
source .venv/bin/activate         # Linux/Mac
pip install -r requirements.txt -r requirements-dev.txt

# banco (idempotente) — alvo vem de SUPABASE_ALVO no .env (dev|oficial); ver docs/AMBIENTES.md
python -m src.comum.testar_conexao
python -m src.banco.migrar --status
python -m src.banco.migrar
# no oficial, só quando o humano pedir: --alvo oficial --confirmar-oficial

# pipeline
python -m src.pipeline --modo backfill
python -m src.pipeline --modo incremental
python -m src.transformacao.validacoes

# app
streamlit run src/app/app.py

# qualidade
ruff check . && ruff format --check .
pytest -q
```

## Lembretes rápidos
- Credenciais só no `.env` (que você **não lê**) e em `st.secrets`. Use `.env.example` como referência dos nomes.
- **Dois bancos**: `dev` (padrão, testes) e `oficial` (entrega, projeto do grupo). Nunca escreva no oficial sem pedido explícito e `--confirmar-oficial`.
- Conexão Supabase pelo **pooler** (porta 5432, usuário `postgres.<project_ref>`), com `sslmode=require`.
- Bronze é **append-only**. Transformação só na silver. Gold só com tabelas que respondem perguntas do PRD.
- Anos de referência vêm do dado (`max(ano)`), nunca fixos no código.
- Ranking v1.5: 5 critérios 30/20/20/15/15 (perfil proximidade), com renda das famílias do Censo 2022 (não PIB per capita), Grande São Paulo fora, aviso de PIB atípico que não muda a nota e `nota_final = nota_base × 0,90` quando há alerta de diluição. O **Top 5 recomendado** (`posicao_recomendada`) pega no máximo 1 cidade por região imediata, sem mudar nota nem posição; quantas ter no total, contando as já abertas, vem do semáforo (`lojas_recomendadas_agora`: 5 só no 2º mês Favorável seguido, 2 ou no máximo 1). Pesos, fator e limites vêm de `gold.metodologia_ranking`.
- Citação do Datacast entre aspas só se estiver em `docs/negocio/datacast_citacoes.md`.
