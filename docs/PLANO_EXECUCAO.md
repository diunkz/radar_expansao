# Plano de execução — 13/12 a 20/12/2026

> Estamos na **última semana** (início do desafio foi 18/11; entrega **20/12/2026**). O enunciado avisa: *"Deixar o n8n para a última semana"* é erro comum → aqui o **n8n começa no D2, em paralelo**.
> Meta: tudo funcionando até **sábado 19/12**; domingo 20/12 é só revisão e entrega.
> **Como trabalhamos:** SDD leve + harness do Claude Code no VS Code (`docs/COMO_TRABALHAMOS.md`). As entregas de cada dia estão quebradas em tarefas T01–T18 com critério de aceite em `docs/TAREFAS.md`.
> Planejamento na **v1.2** (13/12): Datacast incorporado, critérios e pesos decididos (30/20/20/15/15 + penalidade de diluição de 10%). Base de negócio em `docs/negocio/`.

---

## 1. Papéis no squad (ajustar aos nomes)

| Papel | Responsabilidade | Começa em |
|---|---|---|
| **R1 – Tech lead / arquitetura** | Revisa e mantém `prd.md`/`spec.md`/`agents.md`, cria repo e Supabase, revisa PRs, conduz o Claude Code nas etapas de banco | D1 |
| **R2 – Ingestão** | Clientes IBGE/BCB, bronze, backfill, incremental (Python) | D2 |
| **R3 – Modelagem silver/gold** | Views e funções SQL, ranking, validações | D2 (estuda o JSON) → D3 |
| **R4 – Automação n8n** | Instância n8n, credencial, workflow incremental, export e print | **D2** |
| **R5 – App e pitch** | Streamlit (começa com dados fictícios no formato da gold), deploy, slides, prints; **dono das citações do Datacast** (ouvir os blocos antes do pitch) | D3 |
| **Todos – Negócio** | Rodar o subagente `analista-negocio-farma` nos marcos do D4, D6 e D7 e decidir o que acatar | D4 |

> Squad menor? Junte R2+R4 e R3+R1. **Todo mundo** registra seus prompts em `prompts/`.

---

## 2. Cronograma dia a dia

| Dia | Data | Entregas | Pronto quando… |
|---|---|---|---|
| **D1** | **Dom 13/12** | ✅ Datacast transcrito, conferido e incorporado (PRD/spec v1.2, `docs/negocio/`) · ✅ Decididos: posicionamento, densidade 15%, penalidade de diluição · Criar Projeto no Claude e subir conhecimento · Squad decide os **[DECIDIR]** restantes (história do cliente, faixa 50–500 mil, limites do semáforo) · ✅ n8n: Cloud (trial) a partir do D5, Docker como plano B · Criar repo GitHub e copiar o kit (com `.claude/`, `.streamlit/`, `.env.example`, `.gitignore`) · **1º commit só com docs** · Supabase de testes (`dev`) e `.env` local com `SUPABASE_ALVO=dev`; pedir à dona do projeto oficial ref, host e senha por canal privado (`docs/AMBIENTES.md`) | Commit `docs(planejamento): ...` no `main`; todos com acesso ao repo e ao Supabase |
| **D2** | **Seg 14/12** | Claude Code: Prompts 0, 1, 2, 3 (estrutura, DDL com `nota_base`/`fator_penalidade` e seeds v1.2, cliente IBGE) · R4: n8n no ar + credencial Postgres (pooler) + nó HTTP de teste gravando 1 payload na bronze · Notebook rápido de exploração (Etapa 2), incluindo a tabela **4714** (área e densidade) | `migrar` idempotente no dev (2ª execução não aplica nada); 6579/2026, 5938/2023 e 4714/2022 na bronze; n8n gravou 1 linha |
| **D3** | **Ter 15/12** | Prompt 4 (BCB + backfill completo) · Prompt 5 (silver) · R5 começa o app com DataFrames fictícios no formato da gold | Bronze completa (98 respostas desde a v1.3; +1 por período novo); silver com Q1, Q2, Q3, Q8, Q10 ✅ |
| **D4** | **Qua 16/12** | Prompt 6 (gold + validações Q1–Q16) · **Revisão do ranking** com o subagente `analista-negocio-farma` (Prompt 6b) e depois pelo squad: o Top 10 faz sentido para farmácia de proximidade? Robustez com pesos iguais; quantas cidades a penalidade troca (> 3 → revisar o fator) · Prompt 7 (incremental Python) | Todas as checagens ✅; Top 5 aprovado e decisão registrada em `prompts/`; incremental não duplica |
| **D5** | **Qui 17/12** | **Troca para o banco oficial** (`docs/AMBIENTES.md` §3: migrar, senha do `app_leitura`, backfill, validações) · Prompt 8 (n8n completo, credencial apontando para o oficial) · **Execução agendada real** (configurar um agendamento extra para daqui a 10 min só para gerar o print, depois voltar para segunda 06:30) · App conectado na gold de verdade | Print verde do n8n em `docs/img/`; JSON exportado em `n8n/` |
| **D6** | **Sex 18/12** | Prompt 9 (refino do app: simulador com/sem penalidade, frases "por quê") · Página "A história do Radar" (T19) · Subagente revisa os textos do app · **Deploy no Streamlit Cloud** · Teste dos 30 segundos com alguém de fora | Link público funcionando |
| **D7** | **Sáb 19/12** | Prompt 10 (README) · Prints do app · **Pitch (6 slides)**, gerado da gold (T20) · Ouvir no áudio as citações usadas (coluna "Ouvido?" de `datacast_citacoes.md`) · `/checar-aderencia` · Ensaio do pitch | Checklist de entrega 100% |
| **D8** | **Dom 20/12** | Folga para imprevistos · Conferência final · **Entrega na plataforma** ("REALIZAR ENTREGA!") | Entregue **cedo** (horário-limite não aparece na página — não arrisque a noite) |

---

## 3. Dependências críticas

```
D1 docs ─► D2 DDL ─► D2/D3 bronze ─► D3 silver ─► D4 gold ─► D5 n8n completo ─► D6 deploy ─► D7 README/pitch
                 └─► D2 n8n grava na bronze (paralelo)        └─► D3 app com dados fictícios (paralelo)
```

---

## 4. Checklist final de entrega (copiar no PR final)

**Repositório**
- [ ] `prd.md`, `spec.md`, `agents.md` atualizados e coerentes com o código
- [ ] `prompts/` com 1 prompt por etapa (mínimo 8) e índice no `prompts/README.md`
- [ ] README com problema, cliente, arquitetura, prints, **link do app**, como rodar, **"Como eu usei IA neste projeto"**
- [ ] `requirements.txt`, `.env.example`, `.gitignore`; nenhuma chave no histórico (`git log -p | grep -i senha` limpo)
- [ ] Histórico com **commits frequentes**, docs antes do código

**Banco (Supabase)**
- [ ] `bronze`, `silver`, `gold` populadas **no projeto oficial** (`migrar --status` sem pendências)
- [ ] Query de rastreabilidade (spec §9) funcionando
- [ ] Checagens Q1–Q17 ✅ (Q15 é informativa: efeito da penalidade conhecido)

**Automação**
- [ ] `n8n/radar_expansao_semanal.json` no repo
- [ ] Print de execução bem-sucedida em `docs/img/n8n_execucao_ok.png`
- [ ] Workflow **ativo** com agendamento semanal

**App**
- [ ] Ranking com filtros por **estado e região**, ⚠️ de diluição e nota com desconto
- [ ] Simulador com os 3 perfis e chave com/sem penalidade
- [ ] Indicadores por município (população, PIB, PIB per capita)
- [ ] Selic, câmbio e IPCA ao longo do tempo
- [ ] Explicação de como o ranking foi calculado (inclui penalidade e limitações)
- [ ] Publicado no Streamlit Cloud com link público

**Apresentação (até 6 slides)**
- [ ] Cliente e problema · Como o Radar resolve · Arquitetura · Ranking final e recomendação · Uso de IA · Próximos passos
- [ ] Citações do Datacast só de `datacast_citacoes.md` e ouvidas no áudio
- [ ] Revisão do subagente `analista-negocio-farma` no roteiro

---

## 5. Riscos e plano B

| Risco | Sinal | Plano B |
|---|---|---|
| IBGE fora do ar / 500 em lote | Erro repetido no mesmo período | Fallback por UF já previsto; se persistir, rodar mais tarde (bronze guarda o que já veio) |
| n8n Cloud indisponível/trial expirado | Sem acesso | O mesmo workflow no Docker local: `docker compose -f n8n/docker-compose.yml up -d` (spec §11). O computador precisa estar ligado na hora do agendamento |
| Conexão do Streamlit Cloud/n8n ao Supabase falha | Timeout / "network unreachable" | Usar a string do **pooler** (IPv4), não a conexão direta |
| Supabase pausado por inatividade (plano gratuito) | Projeto "paused" no painel | Reativar no painel; manter o agendamento do n8n ativo |
| Ranking "estranho" (cidade com PIB per capita inflado no topo) | Revisão do D4 | Resolvido na T08: a nota usa a renda das famílias (PRD §5.2). Plano B: PIB per capita limitado no percentil 90 |
| Penalidade de diluição mexe demais no topo, ou só pega cidades do agro | Q15 no D4 | Rever o fator (ex.: 0,05) com o squad, registrar no PRD/spec e na metodologia; explicar no app |
| Citação errada do Datacast no pitch | Frase fora de `datacast_citacoes.md` | Trocar por paráfrase sem aspas |
| PIB 2024 publicado no meio da semana | Novo período em `/periodos` do 5938 | Ótimo: rodar o incremental e mostrar no pitch que o Radar se atualizou sozinho |
| Falta de tempo | D5 sem gold pronta | Corte de escopo nesta ordem: sliders livres do simulador (ficam só os 3 perfis) → robustez → página Município → semáforo detalhado (fica a leitura geral). **Nunca cortar**: n8n, rastreabilidade, prompts, README, alerta/penalidade de diluição |
