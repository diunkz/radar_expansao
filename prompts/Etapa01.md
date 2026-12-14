# Registro de IA — Etapa 1 | Planejamento

**Projeto:** Radar de Expansão — rede de farmácias  
**Linha documentada:** branch `docs/etapa-01` (Rodrigo Moraes)  
**Versão do registro:** 1.1 | **Data:** 14/12/2026  
**Documentos de referência:** `prd.md`, `spec.md` e `agents.md` **v1.3** (a versionar; última versão no repositório: v1.2, commit `b5cf686`)

> **Para que serve este arquivo.** A Etapa 1 do time correu em **três linhas paralelas** (seção 2). Este registro documenta a linha `docs/etapa-01` como **insumo para a fusão numa versão única**, não como defesa de uma versão. Mostra o que a linha propôs, com qual evidência, onde converge com as outras, onde diverge e o que o time precisa decidir.
>
> **Atenção ao nome:** a "v1.2" dos documentos desta linha **não tem relação** com a branch `feat/radar-v1.2`.
>
> **Legenda:** ✅ decidido ou validado · 🟡 aprovação implícita · 🤖 só validação por IA · ⬜ pendente · ⚠️ divergência ou risco

---

## 1. Decisões do time — PRIORIDADE

### 1.1. Fusão das três linhas (bloqueia todo o resto)

| ID | Decisão | Situação nas linhas | Recomendação desta linha | Responsável | Status |
|---|---|---|---|---|---|
| **T0** | Qual linha é a base da versão única | `feat/radar-v1.2` está em Gold + teste do n8n (49 commits); `diunkz_branch` e `docs/etapa-01` estão em planejamento | Usar a `feat/radar-v1.2` como base técnica, por estar implementada e testada, e trazer para ela as contribuições da seção 2.2; decidir tema a tema (F1–F9) | Time | ⬜ |
| **T0b** | Convenção do registro de prompts | `NNN_etapa_assunto.md` com índice e modelo (`feat`); `01-planejamento.md` (`diunkz`); `etapa_01_*` (esta linha) | Adotar a convenção da base escolhida em T0; este arquivo é renomeado ou vira um item do índice | Time | ⬜ |
| F1 | Recorte geográfico | Só SP (esta) · Brasil, sem capitais e sem a Grande SP (`feat`) · Brasil (`diunkz`) | Depende do cliente e do prazo; a `feat` já tem o Brasil carregado | Time | ⬜ |
| F2 | Faixa de população | Filtro 50 mil–500 mil (esta e `feat`) · critério de 30% com penalização proporcional (`diunkz`) | Filtro, não critério: a faixa diz quem é elegível, não quem é melhor | Time | ⬜ |
| F3 | Crescimento populacional | Censo 2022 → estimativa mais recente (esta e `feat`) · "últimos 5 anos" (`diunkz`), que atravessa a mudança de base | Censo 2022 → estimativa mais recente (D1) | Time | 🟡 Convergente em 2 de 3 |
| F4 | Poder de compra | PIB por habitante + alerta industrial (esta) · renda das famílias do Censo 2022 + aviso de PIB atípico (`feat`) · PIB por habitante + PIB total (`diunkz`) | Renda das famílias, pela evidência da seção 2.3 | Time | ⚠️ |
| F5 | Critérios e pesos | 3 critérios, 35/35/30 (esta) · 5 critérios, 30/20/20/15/15, com 60+ e densidade (`feat`) · 4 critérios, 30/30/25/15 (`diunkz`) | Escolher com F4; manter a decomposição em `contrib_*` (seção 2.1) | Time | ⬜ |
| F6 | Diluição de renda | Inexistente (esta e `diunkz`) · alerta + nota × 0,90 (`feat`) | Avaliar junto com F5 | Time | ⬜ |
| F7 | Sensibilidade dos pesos | 6 cenários, `vezes_top10` e robustez (esta) · 3 perfis, regra "7 de 10", simulador (`feat`) · inexistente (`diunkz`) | Combinar: perfis da `feat` + contagem de vezes no top 10 desta linha | Time | ⬜ |
| F8 | Correlação entre critérios | Spearman na Etapa 5 (só esta) | Incorporar à base: com 5 critérios, o risco de contagem dupla cresce | Time | ⬜ |
| F9 | Contexto macro | Juro real aproximado (esta) · diferença entre o IPCA de farmácia e o IPCA geral, semáforo (`feat`) · Selic, IPCA e dólar (`diunkz`) | Complementares: incorporar o juro real ao semáforo | Time | ⬜ |

### 1.2. Bloqueiam o merge da `docs/etapa-01` (se ela for mantida após T0)

| ID | Decisão | Por que importa | Recomendação | Responsável | Status |
|---|---|---|---|---|---|
| T1 | Escopo-base: farmácias, SP, 50 mil–500 mil, pesos 35/35/30 | Cliente e recorte foram escolha do solicitante; faixa e pesos foram propostos pela IA | Decidir dentro de F1, F2 e F5 | Time | ⬜ |
| T2 | Formalizar D1 e **rever D2** | D1 converge com a `feat`. D2 depende do valor adicionado industrial, que a `feat` registra como publicado só até 2021 e com parte do petróleo classificada como serviço | D1: aprovar. D2: substituir pela decisão de F4 | Time | ✅ D1 (solicitante) · ⚠️ D2 |
| T3 | Formalizar B1 e B2 | Entraram no prompt da v1.2 como "aprovadas pelo time" antes de aprovação formal. B1 depende de D2 | B2: confirmar. B1: cai junto com D2, se ela cair | Time | 🟡 Implícita |
| T4 | Revisão humana e Pull Request | Critério de aceite 1 do PRD; o AGENTS exige revisão humana. Nenhum PR aberto até `b5cf686` | Um revisor por documento | [nomes] | ⬜ |
| T5 | SPEC §6 desatualizada | Ainda lista `etapa_01_planejamento.md`, `etapa_01_revisao_documentacao.md` e `etapa_01_ajustes_validacao.md`; o repositório tem `Etapa01.md` e, agora, este arquivo | Corrigir a SPEC §6 no mesmo commit deste arquivo, ou após T0b | [nome] | ⬜ |
| T6 | Arquivos-base vazios | Em `b5cf686`, `README.md`, `.gitignore`, `.env.example` e `requirements.txt` têm 0 byte. **`.gitignore` vazio expõe o `.env` ao primeiro `git add .`** | Antes de qualquer credencial local, trazer o `.gitignore` da `diunkz_branch` (commit `5d38692`) ou da `feat` | [nome] | ⚠️ Urgente |

### 1.3. Antes da Etapa 2

| ID | Decisão | Status |
|---|---|---|
| T7 | Plano B para a população do Censo 2022 por API | ✅ **Resolvida por evidência:** agregado 4714, variável 93, 1 chamada para todo o país (`feat/radar-v1.2`, `docs/REFERENCIA_APIS.md`, commit `c74afb5`, teste de 13/12/2026). Incorporada na v1.3 |
| T8 | Plano B se o valor adicionado industrial não existir por município | ⚠️ **Gatilho provavelmente acionado** (seção 2.3); decidir junto com F4, sem esperar a Etapa 2 |
| T8b | Valores de `JANELA_RECAPTURA` e padrão de `FORCAR_RECALCULO` | ⬜ Nomeados na v1.2, sem valor |
| T8c | Meses sem publicação da Selic | ⬜ A `feat` registra que a série 432 é diária **em dias corridos** e usa o último dia do mês até hoje; pode resolver o item 5 da SPEC §9 se incorporado |

### 1.4. Na Etapa 5 (não bloqueiam agora)

| ID | Decisão | Status |
|---|---|---|
| T9 | Valor de `LIMIAR_VA_INDUSTRIA` (referência: percentil 90) | ⬜ Perde o sentido se D2 cair |
| T10 | Tolerância numérica entre `nota_final` e a soma das contribuições | ⬜ |
| T11 | O que fazer se o Spearman indicar \|rho\| > 0,7 (o PRD prevê só relatar) | ⬜ |

### 1.5. Pendências de registro (ação, não decisão)

- [ ] Preencher o nome do assistente revisor e dos revisores humanos.
- [ ] Anexar as respostas integrais do ChatGPT nas interações 4 e 6 (tabela de alterações e lista de conflitos); hoje há só a síntese.
- [ ] Preencher o SHA do commit da v1.3 e deste arquivo na seção 7.
- [ ] Registrar se `b5cf686` teve conversa de IA associada (não há transcrição; ver seção 3).

---

## 2. O que a `docs/etapa-01` traz para a versão única

Comparação feita termo a termo com os documentos das outras duas linhas, nas pontas `30eff73` (`feat/radar-v1.2`) e `5d38692` (`diunkz_branch`).

### 2.1. Contribuições exclusivas desta linha

| Contribuição | O que é | Situação nas outras linhas | Onde está aqui |
|---|---|---|---|
| Decomposição da nota (`contrib_*`) | Valor bruto, nota e contribuição ponderada de cada critério; a soma das contribuições é a nota final | A `feat` guarda notas e valores brutos, mas não a contribuição ponderada | PRD §5, SPEC §4.3 |
| Correlação de Spearman | Correlações pareadas das notas entre elegíveis; \|rho\| > 0,7 é relatado como risco de contagem dupla | Ausente nas duas | PRD §5, SPEC §8 |
| Juro real aproximado | Selic e IPCA de 12 meses na mesma base anual, rotulado como aproximado | Ausente; a `feat` tem o IPCA de farmácia menos o IPCA geral (complementar) | PRD §4, SPEC §4.3 |
| Contagem de vezes no top 10 | `vezes_top10` e `classificacao_robustez` sobre 6 cenários | A `feat` usa a regra "7 de 10" com pesos iguais (resultado registrado na v1.3 dela: 6 de 10, ranking sensível) | PRD §5, SPEC §4.3 |

### 2.2. Convergências (já cobertas pela `feat`)

| Tema | Esta linha | `feat/radar-v1.2` |
|---|---|---|
| Crescimento | Censo 2022 → estimativa mais recente | Igual |
| Controle de execução | `bronze.controle_execucao` + hash de JSON canônico | `bronze.log_execucao` por lote + `md5(payload)` com chave única (URL + hash) |
| Mês fechado | `mes_completo`, 36 meses até o último mês fechado | `mes_completo`, pela data de São Paulo |
| Bronze persistente | JSONB, sem `DROP`/`TRUNCATE`; `drop_bronze.py` proibido | Bronze só acrescenta; reexecutar não duplica |
| Faixa de 50 mil a 500 mil | Filtro de elegibilidade | Filtro de elegibilidade |

### 2.3. Superada por evidência de outra linha

**D2 — alerta pela participação da indústria no valor adicionado.** A `feat/radar-v1.2` registra no `prd.md` §5.2 (decisão T08, 13/12/2026) que:

- o IBGE só publicou o detalhamento do PIB por setor até **2021**;
- parte do PIB do petróleo aparece como **serviço**, então tirar a indústria não resolve;
- a renda das famílias do Censo 2022 corrige o caso-teste: Maricá-RJ tem PIB de R$ 656 mil por pessoa ao ano, mas renda de R$ 1.708 por pessoa ao mês, perto da média do Brasil (R$ 1.638). Com o PIB, ela era a 1ª do ranking.

O teste **não foi reproduzido nesta linha**: a afirmação é da `feat`, com a referência indicada. Por isso a D2 aparece como ⚠️ em T2, e não como removida.

### 2.4. Incorporado da `feat` nesta linha (v1.3)

| Item | Solução testada | Evidência |
|---|---|---|
| População do Censo 2022 | Agregado 4714, variável 93, `localidades=N6[all]`, 1 chamada (≈ 2 MB, ≈ 14 s) | `feat/radar-v1.2`, `docs/REFERENCIA_APIS.md`, commit `c74afb5`, teste de 13/12/2026 |
| Câmbio, SGS 10813 | Cotação de **compra** (R$/US$): 5,7401 em 11/12/2026, contra 5,7407 da série 1 (venda) | Idem |
| Selic, SGS 432 | Traz **datas futuras** (consulta de 01/11/2026 a 31/01/2027 retornou dados até 27/01/2027); a Silver só aceita datas até hoje, na data de São Paulo | Idem |

---

## 3. Linha do tempo

### 3.1. As três linhas no repositório `diunkz/radar_expansao`

| Linha | Autor | Período dos commits | Commits desde `878c3e4` | Estágio | Ferramenta de IA | Registro de prompts |
|---|---|---|---|---|---|---|
| `main` | diunkz | 10/12/2026 19:48 (−04) | — | Estrutura inicial (`878c3e4`) | — | `prompts/.gitkeep` |
| `feat/radar-v1.2` | dglimads | 13/12/2026 19:13 → 23:02 (−03) | 49 | PRD v1.7; Bronze, Silver e Gold implementadas; teste do n8n gravando na Bronze | Claude / Claude Code | 11 arquivos `NNN_*.md` + índice |
| `diunkz_branch` | diunkz | 14/12/2026 01:11 → 01:13 (−04) | 2 | Planejamento v1.0 | Gemini (web) | `01-planejamento.md`, checklist desmarcado |
| `docs/etapa-01` | RodrigoMoraes_ | 14/12/2026 10:13 → 11:17 (−03) | 3 | Planejamento v1.2 (v1.3 a versionar) | ChatGPT + assistente revisor | `Etapa01.md` + este arquivo |

### 3.2. Interações desta linha

| # | Ferramenta | Entrada | Saída | Versão | Commit |
|---|---|---|---|---|---|
| 1 | ChatGPT | Briefing da Fase 2 | Roadmap em 8 etapas | — | — |
| 2 | ChatGPT | Farmácias, recorte SP, repositório e Supabase existentes | Primeira versão de PRD, SPEC e AGENTS | v1.0 | não versionada |
| 3 | Assistente revisor | v1.0 + histórico da Fase 1 | Revisão crítica e duas decisões (D1, D2) | — | — |
| 4 | ChatGPT | Prompt de revisão (D1–D11, I1–I4) | Documentos atualizados | v1.1 | prompt em `34b011c`; documentos em `236f3fa` |
| 5 | Assistente revisor | v1.1 | 5 ajustes (A1–A5) e 2 decisões (B1–B2) | — | — |
| 6 | ChatGPT | Prompt de ajustes | Documentos atualizados | v1.2 | `b5cf686` |
| 7 | Assistente revisor | v1.2 | Aprovado para commit | — | — |
| 8 | Assistente de Git | Passo a passo de clone, branch e commit | Commits `34b011c` e `236f3fa` publicados | — | `34b011c`, `236f3fa` |
| 9 | Assistente revisor | Três registros de IA | Primeiro registro consolidado (não versionado) | — | — |
| 10 | Assistente revisor | Histórico Git + transcrição do chat de Git + repositório | Comparação das três linhas | — | — |
| 11 | Assistente revisor | Pedido de incorporar as soluções testadas | Documentos atualizados | v1.3 | ⬜ a versionar |
| 12 | Assistente revisor | Pedido de montar o registro | Este arquivo (v1.1 do registro) | — | ⬜ a versionar |

---

## 4. Checklist antes e depois

A coluna **Commit** indica onde a mudança está versionada.

### 4.1. Com validação humana

| ID | Item | Antes | Depois | Validação | Commit |
|---|---|---|---|---|---|
| P1 | Cliente | Academias (sugestão inicial da IA) | Rede de farmácias | ✅ Humana — solicitante | `236f3fa` |
| P2 | Recorte geográfico | Brasil | Estado de São Paulo (UF 35) | ✅ Humana — solicitante; reaberta em F1 | `236f3fa` |
| D1 | Crescimento populacional | Dois últimos anos de estimativa | Censo 2022 → estimativa mais recente, anualizado | ✅ Humana — solicitante (formalizar em T2) | `236f3fa` |
| D2 | Distorção do PIB por habitante | Sem tratamento | `alerta_pib_industrial` pela participação da indústria no valor adicionado | ✅ Humana — solicitante · ⚠️ reaberta (seção 2.3) | `236f3fa` |
| A1 | Nome dos registros de prompts | Hífen (`etapa-01-...`) | Sublinhado (`etapa_01_...`) na SPEC | ⚠️ **Divergente:** o arquivo versionado se chama `prompts/Etapa01.md` (T5, T0b) | `b5cf686` (SPEC) |
| R1 | Registro de IA | Três arquivos separados | Um arquivo, com prompts integrais, checklist e pendências | ✅ Humana — pedido do solicitante | ⬜ |
| G1 | Linha oficial e convenção | — | Registro como insumo da fusão; nome `prompts/etapa_01_registro_ia.md`, padrão da SPEC desta linha | ✅ Humana — solicitante, 14/12 | ⬜ |
| V3 | Soluções de API testadas na `feat` | Três pendências "[A CONFIRMAR]" | Censo pelo agregado 4714; SGS 10813 = compra; SGS 432 com datas futuras filtradas | ✅ Humana — pedido do solicitante · 🤖 incorporação | ⬜ v1.3 |

### 4.2. Com aprovação implícita (formalizar em T1 e T3)

| ID | Item | Antes | Depois | Validação | Commit |
|---|---|---|---|---|---|
| P3 | Faixa populacional | — | 50 mil a 500 mil, limites inclusivos | 🟡 Implícita · converge com a `feat` | `236f3fa` |
| P4 | Pesos do ranking | — | 35/35/30 | 🟡 Implícita · reaberta em F5 | `236f3fa` |
| B1 | Cenário `sem_alerta_pib_industrial` | Regra em aberto | Percentil recalculado; excluídos com `NULL`; alerta `NULL` não exclui; 6 cenários | 🟡 Implícita · depende de D2 | `b5cf686` |
| B2 | Duas populações para o ano do PIB | Regra em aberto | Censo prevalece; `pib_hab_aproximado = false` | 🟡 Implícita | `b5cf686` |

### 4.3. Só com validação por IA (aguardam revisão humana em T4)

**v1.0 → v1.1 (`236f3fa`)**

| ID | Item | Antes (v1.0) | Depois (v1.1) | Validação |
|---|---|---|---|---|
| P5 | Bronze | Transitória na Fase 1 | Persistente, JSONB, sem `DROP`/`TRUNCATE` | 🤖 Só IA · converge |
| D3 | Denominador do PIB por habitante | Regra que não se aplicava | Mesmo ano quando houver; senão, estimativa mais recente com `pib_hab_aproximado = true` | 🤖 Só IA |
| D4 | Sensibilidade dos pesos | Inexistente | `gold.ranking_sensibilidade`, 6 cenários, `vezes_top10`, `classificacao_robustez` | 🤖 Só IA |
| D5 | Explicação da posição | Só notas | Valor bruto, nota e `contrib_*`; barras empilhadas | 🤖 Só IA · exclusiva |
| D6 | Definição da nota | "Classificação percentílica crescente" | `PERCENT_RANK() × 100`, exemplo numérico conferido | 🤖 Só IA · converge |
| D7 | Correlação entre critérios | Inexistente | Spearman na Etapa 5 | 🤖 Só IA · exclusiva |
| D8 | Filtro territorial | Região e estado | Regiões intermediárias e imediatas | 🤖 Só IA |
| D9 | Contexto macro | "36 meses recentes" | Até o último mês fechado, `mes_completo`, IPCA 12m, juro real aproximado | 🤖 Só IA |
| D10 | Reaproveitamento da Fase 1 | Sem adaptação | `drop_bronze.py` proibido; lote a lote; UPSERT; Gold em transação; `dtype=str` | 🤖 Só IA |
| D11 | Controle de execução | Hash sem forma canônica | `bronze.controle_execucao` com `run_id`; hash de JSON canônico | 🤖 Só IA · converge |
| I1 | Nomes das notas | `score_*` × `nota_*` | Só `nota_*` | 🤖 Só IA |
| I2 | Parâmetros do ranking | Repetidos | Fonte única `config/parametros.py` | 🤖 Só IA |
| I3 | Calendário | Sem regra para séries diárias | `dim_calendario` diária; `frequencia` D/M/A | 🤖 Só IA |
| I4 | Janela macro | Ambígua | Resolvida por D9 | 🤖 Só IA |

**v1.1 → v1.2 (`b5cf686`)**

| ID | Item | Antes (v1.1) | Depois (v1.2) | Validação |
|---|---|---|---|---|
| A2 | Valores de rede | Removidos | Timeout 30 s, 3 tentativas, lote 50 | 🤖 Só IA |
| A3 | Lista de parâmetros | Incompleta no AGENTS | 9 parâmetros iguais em AGENTS e SPEC | 🤖 Só IA |
| A4 | Recálculo da Gold | "Conforme necessidade" | Só com `respostas_novas > 0` ou `FORCAR_RECALCULO` | 🤖 Só IA |
| A5 | Atributos da sensibilidade | Repetição sem explicação | Explicada, com teste de consistência | 🤖 Só IA |

**v1.2 → v1.3 (a versionar)**

| ID | Item | Antes (v1.2) | Depois (v1.3) | Validação |
|---|---|---|---|---|
| E1 | Censo 2022 | Agregado e variável "[A CONFIRMAR]" | Agregado 4714, variável 93, `N6[all]`, recorte de SP na Silver; área e densidade só na Bronze | 🤖 Incorporação · evidência da `feat` |
| E2 | SGS 10813 | Compra ou venda "[A CONFIRMAR]" | Compra (R$/US$), rótulo no painel | 🤖 Incorporação · evidência da `feat` |
| E3 | SGS 432 | Sem tratamento de datas futuras | Bronze como veio; Silver até hoje, pela data de São Paulo; teste novo na SPEC §8 | 🤖 Incorporação · evidência da `feat` |
| E4 | Regra de evidência | AGENTS proibia tratar integração como testada | Permite, com ✅ e a evidência citada (branch, arquivo, commit, data) | 🤖 Só IA |

Pendências "[A CONFIRMAR — Etapa 2]": PRD 12 → 8; SPEC 17 → 12.

---

## 5. Itens técnicos a confirmar na Etapa 2

Não são decisões do time; serão resolvidos testando as APIs (SPEC §9, v1.3).

1. Variáveis e unidades do valor adicionado total, industrial e de serviços (agregado 5938). **Pode deixar de ser necessário** se D2 cair (T8).
2. Variável do IPCA acumulado em 12 meses (agregado 7060). A `feat` registra a variável **2265**: candidata à próxima incorporação.
3. Rotas da hierarquia intermediária e imediata na API de Localidades. A `feat` registra `?view=nivelado` e o caso do município novo `5101837`.
4. Anos disponíveis, unidades, tamanho viável de lote e formato dos endpoints.
5. Meses sem publicação da Selic (ver T8c).
6. Universo de elegíveis (só após a coleta real).

✅ Resolvidos na v1.3: população do Censo 2022, natureza da SGS 10813 e datas futuras da SGS 432 (seção 2.4). Na Etapa 2 desta linha, basta repetir as chamadas como teste de fumaça.

---

## 6. Interações detalhadas

### Interação 1 — Roadmap do projeto (ChatGPT)

**Prompt do usuário (trecho literal):**

> Agora temos o projeto integrador da Fase 2, vou passar o briefing doq precisamos. Separe por etapas e da maneira mais objetiva possível, temos pouco tempo disponível. Lembre-se que vamos passo a passo e precisamos de commits recorrentes no Github

**Material entregue à IA:** briefing da Fase 2 (oito etapas, dados mínimos IBGE/BCB, três documentos obrigatórios, Bronze/Silver/Gold, n8n e Streamlit).

**Resposta da IA:** roadmap incremental em oito etapas, com validação por etapa e recomendações de stack, arquitetura e versionamento (Conventional Commits).

**Decisão humana:** restringir o MVP a São Paulo e trocar a vertical sugerida (academias) por rede de farmácias.

### Interação 2 — Escopo e primeira versão dos documentos (ChatGPT)

**Prompt do usuário (trecho literal):**

> Vamos alterar o cliente para rede de farmácias. Já temos o repositório github e supabase. O time combinou que hoje entregariamos a ETAPA 1 (planejamento), vamos focar em realizar essa etapa

**Informações fornecidas:** repositório `diunkz/radar_expansao` e projeto Supabase já criados; `prd.md`, `spec.md` e `agents.md` vazios.

**Resposta da IA (v1.0):**

- `prd.md`: problema, público, perguntas, critérios (35/35/30), escopo e aceite.
- `spec.md`: arquitetura, endpoints a validar, schemas, regras, lotes, atualização e automação.
- `agents.md`: organização, convenções, restrições, fluxo Git e critérios de pronto.
- Arquivos-base: `README.md`, `.gitignore`, `.env.example`, `requirements.txt`.

**Decisões incorporadas:** farmácias, recorte paulista, infraestrutura existente, Bronze histórica e distinção entre PIB por habitante aproximado e o indicador oficial.

### Interação 3 — Revisão crítica da v1.0 (assistente revisor)

**Pedido do solicitante:** revisar os três documentos e propor melhorias de análise com base no histórico da Fase 1 (Radar Legislativo).

**Principais achados:**

- Crescimento entre dois anos de estimativa pode atravessar a mudança de base do Censo 2022 ou usar janela curta demais.
- PIB por habitante distorcido em municípios industriais (refinarias, polos, logística).
- Denominador do PIB por habitante descrito de forma que na prática nunca se aplicava.
- Ranking sem análise de sensibilidade nem decomposição das contribuições; percentil sem definição exata.
- Filtros de região e estado sem efeito com um único estado.
- Contexto macro com meses incompletos e taxas não comparáveis (Selic anual × IPCA mensal).
- Decisões da Fase 1 que precisavam de adaptação: `drop_bronze.py`, DROP na Gold, processamento em memória, maiúsculas sem acento na exibição.
- Incoerências entre PRD e SPEC: `nota_*` × `score_*`, pesos repetidos, calendário, janela de 36 meses.

**Decisões da equipe (solicitante):**

| Tema | Opções apresentadas | Decisão |
|---|---|---|
| Crescimento populacional | Censo 2022 → estimativa mais recente; ou 2024 → 2025 | Censo 2022 → estimativa mais recente |
| Distorção do PIB por habitante | (1) alerta por valor atípico; (2) participação industrial no VA; (3) VA de serviços por habitante | Opção 2; opção 3 como evolução futura |

### Interação 4 — Execução da revisão v1.1 (ChatGPT)

**Prompt:** redigido pelo assistente revisor e executado no ChatGPT, com os três documentos v1.0 anexados. Nome de trabalho: `etapa-01-revisao-documentacao.md`. **Versionado como `prompts/Etapa01.md` no commit `34b011c`** (conteúdo idêntico ao bloco abaixo; conferido byte a byte).

<details>
<summary>Prompt integral — Manutenção da documentação da Etapa 1</summary>

````markdown
# PROMPT — Manutenção da documentação da Etapa 1 | Radar de Expansão

## Papel
Você é um engenheiro e analista de dados sênior revisando a documentação de planejamento de um projeto acadêmico (Projeto Integrador — Fase 2). Sua tarefa é ATUALIZAR os três arquivos anexados (prd.md, spec.md, agents.md) incorporando uma revisão técnica já aprovada pelo time. Não é para reescrever o projeto do zero.

## Contexto do projeto
- Projeto: Radar de Expansão. Cliente: rede fictícia de farmácias. Recorte do MVP: municípios do estado de São Paulo (UF 35), entre 50 mil e 500 mil habitantes.
- Objetivo: ranking exploratório dos 10 municípios mais atrativos para avaliação de abertura de lojas e painel com contexto macroeconômico (IPCA, Selic, dólar).
- Stack: Python + requests + pandas, PostgreSQL no Supabase, arquitetura Bronze → Silver → Gold, n8n (agendamento) + GitHub Actions (execução), Streamlit Cloud (painel).
- Fontes: IBGE (Localidades; agregados 6579 população, 5938 PIB municipal, 7060 IPCA) e BCB/SGS (432 Selic, 10813 dólar).
- Fase 1 (Radar Legislativo), cujos componentes serão reaproveitados: main.py (orquestração), carga_bronze.py, drop_bronze.py, carga_silver.py, carga_gold.py, correcao_texto.py (normalização: maiúsculas e sem acento), test_silver.py, test_gold.py, dicionário CHAVES_POR_TABELA (chaves de deduplicação por tabela) e mapeamento CONVERSAO_TIPOS (tipos pandas → PostgreSQL). Na Fase 1, a Bronze era transitória (excluída ao fim da execução), Silver e Gold eram recriadas com DROP + CREATE + INSERT, e o processamento só em memória causou timeouts.
- Estamos na Etapa 1 (Planejamento). Nenhuma API foi testada ainda. A Etapa 2 é a exploração das APIs.

## Regras obrigatórias para esta tarefa
1. Preserve a estrutura, a numeração de seções e todo o conteúdo atual que não for contradito pelas mudanças abaixo. Edite de forma cirúrgica.
2. NÃO invente dados de API: números de agregados ou variáveis não listados aqui, anos disponíveis, unidades, limites de requisição, contagem de municípios. Quando a mudança depender disso, escreva o requisito e marque exatamente com: **[A CONFIRMAR — Etapa 2]**. Inclua também o item na seção de decisões em aberto.
3. Não escreva código Python. Na SPEC, só DDL/SQL ou pseudocódigo curto, quando ajudar a fixar uma regra.
4. Use nomes de colunas e tabelas iguais nos três arquivos (ver "Correções de incoerência entre os documentos", item 1).
5. Escreva em português do Brasil, em tom técnico e objetivo, sem emojis.
6. Atualize a versão de cada arquivo de 1.0 para 1.1, mantenha a data 14/12/2026 e adicione ao final de cada arquivo uma seção "Histórico de alterações" com a linha da v1.1.

## Decisões aprovadas pelo time (aplicar como definitivas)

### D1. Crescimento populacional: Censo 2022 → estimativa mais recente
- Problema: as estimativas municipais do agregado 6579 mudam de base metodológica com o Censo 2022. Uma comparação que atravesse essa mudança mistura crescimento real com a revisão da base, e dois anos seguidos de estimativa formam uma janela curta demais.
- Regra: crescimento anualizado = (P_recente / P_censo2022)^(1 / (ano_recente − 2022)) − 1. P_censo2022 é a população do Censo Demográfico 2022 e P_recente é a estimativa mais recente com valor válido.
- Nunca calcular crescimento entre uma estimativa anterior a 2022 e outra posterior.
- A população do Censo 2022 vem de um agregado do IBGE diferente do 6579: incluir na tabela de fontes do PRD e nos endpoints da SPEC com número de agregado e variável **[A CONFIRMAR — Etapa 2]**.
- Registrar como limitação: data de referência do Censo (1º de agosto de 2022) diferente da data das estimativas (1º de julho), diferença considerada desprezível; e o fato de a estimativa ser um modelo de projeção.
- Elegibilidade: substituir "pelo menos dois anos distintos de estimativa" por "população do Censo 2022 válida e > 0 e estimativa mais recente válida".
- A faixa de 50 mil a 500 mil habitantes continua aplicada à estimativa mais recente.

### D2. Distorção do PIB por habitante: marcação pela composição do valor adicionado (opção 2)
- Problema: municípios com refinaria, polo industrial, centro logístico ou royalties têm PIB por habitante alto que não representa o consumo local. O percentil reduz o tamanho da distorção, mas não muda a ordem.
- Regra: obter do agregado 5938 o valor adicionado bruto total e o da indústria (e, se houver, o de serviços) **[A CONFIRMAR — Etapa 2: variáveis]**. Calcular participacao_industria_va = VA indústria / VA total.
- Criar a flag booleana alerta_pib_industrial = participacao_industria_va > LIMIAR_VA_INDUSTRIA. O limiar é um parâmetro único de configuração, calibrado na Etapa 5 pela distribuição dos municípios elegíveis (sugestão inicial: percentil 90 da participação), com o valor escolhido registrado na documentação.
- A flag NÃO exclui o município e NÃO altera a nota no cenário base. Ela aparece na Gold e no painel, ao lado do município, com texto explicativo.
- Incluir no cenário de sensibilidade (D4) um cenário "sem municípios com alerta_pib_industrial", para mostrar o impacto.
- Documentar como evolução futura (fora do MVP) a troca do PIB total por VA de serviços por habitante.

## Demais melhorias aprovadas

### D3. Denominador do PIB por habitante
O último PIB municipal tem defasagem de alguns anos. Regra: usar como denominador a população do mesmo ano do PIB quando ela existir na Silver (Censo 2022 ou estimativa daquele ano). Se não existir, usar a estimativa mais recente e marcar pib_hab_aproximado = true. Exibir sempre o ano-base do PIB e o ano da população usada. Remover a frase vaga "preferir população do mesmo ano do PIB, se disponível".

### D4. Sensibilidade dos pesos
Pesos base: população 35%, crescimento 35%, PIB por habitante 30%. Criar gold.ranking_sensibilidade com os cenários: base; pesos iguais (1/3 cada); cada critério com +10 p.p. (redistribuindo −5 p.p. nos outros dois); cenário sem municípios com alerta_pib_industrial. Para cada município: posição por cenário, vezes_top10 e classificacao_robustez (ex.: "robusto" se top 10 em todos os cenários). O Streamlit pode oferecer pesos ajustáveis recalculando apenas a soma ponderada das notas já gravadas na Gold, sem acessar Bronze ou Silver.

### D5. Explicação de cada posição
Em gold.ranking_expansao, guardar para cada critério o valor bruto, a nota (0–100) e a contribuição (peso × nota): contrib_populacao, contrib_crescimento, contrib_pib_habitante. O painel deve mostrar barras empilhadas de contribuição por município.

### D6. Definição exata da nota
nota = PERCENT_RANK() OVER (ORDER BY valor) × 100, sobre os municípios elegíveis: o menor valor recebe 0, o maior recebe 100 e valores empatados recebem a mesma nota. Se todos os valores forem idênticos, nota = 50. Incluir no PRD um exemplo numérico com 5 municípios. Python e SQL devem dar o mesmo resultado.

### D7. Correlação entre critérios
Na Etapa 5, calcular a correlação de Spearman entre as três notas dos municípios elegíveis e documentar o resultado. Se |rho| > 0,7 entre dois critérios, registrar o risco de peso em dobro. É um requisito de validação, não de cálculo do ranking.

### D8. Filtro territorial útil com um único estado
Com só SP, os filtros de "região" e "estado" não discriminam nada. Adotar a hierarquia do IBGE de regiões geográficas intermediárias e imediatas (API de Localidades). Trocar ou complementar silver.dim_regiao por dim_regiao_intermediaria e dim_regiao_imediata, com FK em dim_municipio. Ajustar os filtros do painel no PRD.

### D9. Contexto macroeconômico
- A janela de 36 meses termina no último mês fechado. O mês corrente nunca entra em agregações mensais. Incluir a coluna mes_completo na Gold.
- Câmbio e Selic diários: agregar por mês (média; Selic também como valor de fim de mês), com o método documentado.
- Incluir IPCA acumulado em 12 meses (variável do agregado 7060 **[A CONFIRMAR — Etapa 2]**) e juro real aproximado = Selic (fim de mês) − IPCA 12m, com rótulo de aproximação.
- Confirmar se a série 10813 é cotação de compra ou de venda e registrar no rótulo **[A CONFIRMAR — Etapa 2]**.
- Deixar explícito que o contexto macro é nacional, apenas informativo, e não entra na nota.
- Frequência de cada fonte: câmbio diário, Selic por reunião do Copom, IPCA mensal, população e PIB anuais. A maioria das execuções semanais não vai encontrar dado novo, e esse é o comportamento esperado.

### D10. Reaproveitamento da Fase 1 com ajustes (registrar na SPEC e, como regras, no AGENTS)
- drop_bronze.py NÃO deve existir neste repositório. Proibir pelo nome no AGENTS.
- Evitar timeouts: gravar cada resposta na Bronze logo após recebê-la, lote a lote, sem juntar tudo em memória. Inserção em lote (ex.: psycopg2 execute_values), não linha a linha.
- Silver: UPSERT (INSERT ... ON CONFLICT), com chaves vindas de CHAVES_POR_TABELA como fonte única.
- Gold: o ranking depende de todos os municípios ao mesmo tempo, então é recalculado inteiro em UMA transação (DELETE + INSERT). NÃO usar DROP TABLE, que derruba o painel durante a carga e apaga permissões e views no Supabase. Registrar na SPEC por que a estratégia mudou em relação à Fase 1.
- CONVERSAO_TIPOS: reaproveitar, mas ler códigos IBGE como texto (dtype=str) antes de qualquer conversão e mapear valores para NUMERIC.
- correcao_texto.py: manter nome_municipio original, com acentos, para exibição, e criar nome_normalizado (maiúsculas, sem acento) para busca e junção.
- test_silver.py / test_gold.py: manter a estrutura e acrescentar testes de análise: soma dos pesos = 1; notas entre 0 e 100; top 10 idêntico em duas execuções seguidas sem dado novo; município com mais de 500 mil habitantes (ex.: capital) fora dos elegíveis; nenhum crescimento calculado através da mudança de base; contribuições somando a nota final.

### D11. Controle de execução e hash
- Criar bronze.controle_execucao: run_id, iniciado_em, finalizado_em, status, origem_gatilho (n8n/manual), chamadas_realizadas, respostas_novas, respostas_inalteradas, erros, mensagem_erro. É a evidência do critério de aceite do n8n.
- hash_payload calculado sobre o JSON em forma canônica (serialização com chaves ordenadas e sem espaços), para uma reordenação de chaves não gerar versão nova falsa.
- Relacionar bronze.api_respostas a controle_execucao por run_id.

## Correções de incoerência entre os documentos
1. Padronizar os nomes das notas como nota_* nos três arquivos: nota_populacao, nota_crescimento, nota_pib_habitante, nota_final. Eliminar score_*.
2. Fonte única dos parâmetros do ranking (pesos, faixa populacional, LIMIAR_VA_INDUSTRIA, janela macro): um módulo de configuração (ex.: config/parametros.py). As colunas de peso na Gold servem apenas como registro dos valores usados em cada execução. O PRD e a SPEC citam essa fonte em vez de repetir os valores em vários lugares, mantendo os valores base declarados uma única vez no PRD.
3. silver.dim_calendario gerada para todo o intervalo diário coberto pelas séries (por causa das chaves estrangeiras de Selic e câmbio). Definir frequencia em ('D', 'M', 'A').
4. Definir "últimos 36 meses" conforme D9.

## Onde aplicar (orientação, não limitação)
- prd.md: fontes (§4), elegibilidade e ranking (§5, com D1, D2, D3, D6), filtros (D8), critérios de aceite (§7, incluindo sensibilidade, flag e controle de execução), riscos (§8, defasagem, mudança de base, distorção industrial, correlação), decisões em aberto (§10), evoluções futuras (faixa etária 60+ do Censo 2022 e concorrência/farmácias por habitante, fora do MVP).
- spec.md: endpoints (Censo 2022, variáveis de VA, IPCA 12m), modelo físico (controle_execucao, hierarquia territorial, colunas novas da Gold, ranking_sensibilidade), estratégias de carga (D10), hash (D11), testes, frequência das fontes, decisões em aberto.
- agents.md: regras de reaproveitamento da Fase 1 (D10), proibição do drop_bronze.py, fonte única de parâmetros, obrigação de marcar [A CONFIRMAR — Etapa 2] em vez de supor dados de API, padrão de nomes nota_*.

## Formato da resposta
1. Os três arquivos COMPLETOS e atualizados, cada um num bloco próprio, na ordem prd.md, spec.md, agents.md, prontos para substituir os atuais.
2. Uma tabela "Resumo das alterações" com: arquivo | seção | o que mudou | decisão de origem (D1–D11 ou Incoerência 1–4).
3. A lista consolidada de todos os itens marcados [A CONFIRMAR — Etapa 2].
4. Uma lista "Conflitos ou dúvidas encontradas": qualquer ponto em que uma instrução deste prompt contradisse o conteúdo atual, ou que você não conseguiu aplicar sem supor algo. Não resolva esses casos por conta própria; descreva-os.
````

</details>

**Resposta da IA (síntese registrada):**

- PRD v1.1: crescimento Censo 2022 → estimativa; alerta de PIB industrial; ranking, sensibilidade e macro; critérios de aceite.
- SPEC v1.1: modelo de dados, contratos e endpoints pendentes, estratégias transacionais, controle de execução e testes.
- AGENTS v1.1: regras de colaboração com IA, nomenclatura, segurança e adaptação da Fase 1.
- Itens não verificados nas APIs marcados como [A CONFIRMAR — Etapa 2].
- Dúvidas devolvidas à equipe: recálculo de percentis após exclusão de alertas, tratamento de VA ausente e prioridade entre fontes populacionais do mesmo ano. **Resolvidas na v1.2 (B1 e B2).**
- Nenhum teste de pipeline, commit ou aprovação humana declarado como executado.

> Resposta integral (tabela de alterações e lista de conflitos): **a anexar.**

### Interação 5 — Validação da v1.1 (assistente revisor)

**Verificado e aprovado:**

- Estrutura preservada; D1–D11 e I1–I4 aplicados; nenhum agregado, ano ou limite inventado.
- [A CONFIRMAR — Etapa 2]: 12 no PRD e 17 na SPEC.
- Nenhum `score_*` como coluna; pesos 35/35/30 declarados uma única vez.
- Exemplo do percentil conferido: 60k, 90k, 90k, 120k, 150k → 0, 25, 25, 75, 100.
- Cenários de +10 p.p. somam 100% (45/30/25, 30/45/25, 30/30/40).
- Acréscimos úteis do modelo mantidos: não arredondar antes de ordenar; nota 50 com um único município.

**Ajustes encontrados:** A1 (nome do arquivo de prompt), A2 (valores de rede removidos), A3 (lista de parâmetros incompleta), A4 ("conforme necessidade" vago e teste de reprodutibilidade sem efeito), A5 (atributos repetidos sem explicação).

**Decisões devolvidas:** B1 e B2, com recomendação do assistente revisor.

### Interação 6 — Execução dos ajustes v1.2 (ChatGPT)

**Prompt:** redigido pelo assistente revisor e executado no ChatGPT, com os três documentos v1.1 anexados. **Ainda não versionado no repositório**; o texto integral fica registrado aqui.

<details>
<summary>Prompt integral — Ajustes pós-validação da Etapa 1</summary>

````markdown
# PROMPT — Ajustes pós-validação da Etapa 1 | Radar de Expansão

## Papel e tarefa
Você é um engenheiro e analista de dados sênior. Aplique SOMENTE os ajustes listados abaixo aos arquivos anexados prd.md, spec.md e agents.md (versão 1.1, já revisada e validada). Não altere nenhum outro conteúdo.

## Regras
1. Edição cirúrgica: preserve estrutura, numeração, redação e todos os itens [A CONFIRMAR — Etapa 2] existentes.
2. Não invente dados de API (agregados, variáveis, anos, unidades, limites).
3. Mantenha os nomes nota_*, contrib_* e os demais contratos já definidos.
4. Atualize a versão de 1.1 para 1.2 nos arquivos alterados, mantenha a data 14/12/2026 e acrescente uma linha da v1.2 no "Histórico de alterações".
5. Português do Brasil, tom técnico, sem emojis, sem código Python.

## Ajustes

### A1. Nome do arquivo de prompts (spec.md §6)
Padronizar com sublinhado os nomes de arquivo em prompts/. Usar: prompts/etapa_01_revisao_documentacao.md e prompts/etapa_01_ajustes_validacao.md (este registro).

### A2. Valores operacionais iniciais (spec.md, estratégia de lotes e requisições)
Restaurar como VALORES INICIAIS, definidos em config/parametros.py e não como limites conhecidos das APIs:
- TIMEOUT_REQUISICAO_S = 30
- MAX_TENTATIVAS = 3 (espera progressiva para 429, 5xx e timeout)
- TAMANHO_LOTE_IBGE = 50 códigos de município por requisição e período
Acrescentar: "valores de partida, a ajustar com base nos testes da Etapa 2".

### A3. Lista completa da fonte única de parâmetros (agents.md §2 e §3)
Incluir na lista de parâmetros de config/parametros.py, além dos já citados: TIMEOUT_REQUISICAO_S, MAX_TENTATIVAS e a janela de recaptura para revisões citada na spec.md §5 (dar a ela um nome de constante, ex.: JANELA_RECAPTURA, e usar o mesmo nome na SPEC).

### A4. Regra objetiva de recálculo da Gold (spec.md §5 e testes)
- Substituir "conforme necessidade" e "quando adequado" por: "a Silver e a Gold são atualizadas quando controle_execucao.respostas_novas > 0 ou quando a execução for manual com recálculo forçado (parâmetro FORCAR_RECALCULO)". Incluir FORCAR_RECALCULO na fonte única de parâmetros (agents.md).
- Ajustar o teste de reprodutibilidade: "duas execuções seguidas com FORCAR_RECALCULO ativo e sem dado novo produzem o mesmo top 10, as mesmas notas e as mesmas posições".

### A5. Campos por município em gold.ranking_sensibilidade (spec.md §4.3)
Acrescentar uma frase: "vezes_top10 e classificacao_robustez são atributos do município, repetidos em todas as linhas de cenário para facilitar a leitura no Streamlit; devem ser idênticos entre as linhas do mesmo município" e incluir esse teste de consistência na lista de testes da Gold.

## Decisões aprovadas pelo time (remover pendências correspondentes de prd.md §10 e spec.md §9)

### B1. Cenário sem_alerta_pib_industrial (prd.md §5, spec.md §4.3)
- As notas são recalculadas por PERCENT_RANK entre os municípios que sobram no cenário.
- Os municípios excluídos continuam na tabela com posicao_cenario = NULL e nota_final_cenario = NULL.
- Saem do cenário apenas os municípios com alerta_pib_industrial = true; alerta NULL (sem VA) não exclui.
- classificacao_robustez usa os 6 cenários como denominador; ser excluído conta como "fora do top 10" naquele cenário.

### B2. Duas populações disponíveis para o ano do PIB (prd.md §5, spec.md §4.3)
Se houver população do Censo e estimativa para o mesmo ano-base do PIB, o denominador é a população do Censo (contagem, não projeção). Nesse caso, pib_hab_aproximado = false.

## Formato da resposta
1. Os arquivos alterados COMPLETOS, cada um num bloco próprio, prontos para substituir os atuais.
2. Tabela "Resumo das alterações": arquivo | seção | o que mudou | ajuste de origem (A1–A5, B1–B2).
3. Lista "Conflitos ou dúvidas encontradas": pontos em que algum ajuste contradisse o texto atual ou não pôde ser aplicado sem supor algo. Não resolva por conta própria; descreva.
````

</details>

**Resposta da IA (síntese registrada):**

- Documentos atualizados para v1.2, preservando os itens [A CONFIRMAR — Etapa 2].
- Histórico da v1.2 acrescentado; pendências de B1 e B2 retiradas das listas de decisões em aberto.
- Constantes com valores iniciais a calibrar na Etapa 2; `JANELA_RECAPTURA` e `FORCAR_RECALCULO` nomeadas, sem implementação.
- Nenhuma chamada de API, teste de integração, commit ou alteração no Supabase executada.

> Resposta integral (tabela de alterações e lista de conflitos): **a anexar.**

### Interação 7 — Validação da v1.2 (assistente revisor)

**Método:** comparação linha a linha v1.1 → v1.2.

- Só os trechos de A1–A5 e B1–B2 foram alterados.
- Pendências de B1 e B2 retiradas do PRD §10 e da SPEC §9; as demais preservadas (12 e 17 marcações).
- `JANELA_RECAPTURA` e `FORCAR_RECALCULO` com o mesmo nome em SPEC e AGENTS.
- Teste de reprodutibilidade exige `FORCAR_RECALCULO` nos três documentos.
- Observações sem bloqueio: frase redundante no PRD §5; históricos citam só os ajustes aplicáveis a cada arquivo.

**Resultado:** aprovado para commit, sujeito à revisão humana (T4).

### Interação 8 — Versionamento guiado (assistente de Git)

**Pedido do solicitante (literal):**

> Vamos com o passo a passo para: Clonar um repositório; Criar uma branch; Colocar arquivo em uma pasta; Realizar o commit na branch criada.

> Passo a Passo, ou seja, me mande uma tarefa, eu executo te confirmo que a execução deu certo. Só depois passamos para a próxima etapa

**Resposta da IA:** comandos um por vez no PowerShell do VS Code, com confirmação por captura de tela a cada passo (13 capturas na transcrição).

**Decisões humanas:**

- **Pasta do prompt:** a IA sugeriu criar `docs/` e depois a raiz. O solicitante corrigiu:
  > Este arquivo etapa-01-revisao-documentacao.md é o primeiro prompt utilizado. minha recomendação seria coloca-lo na pasta PROMPTS, estou errado ?

  A IA concordou, e o arquivo entrou como `prompts/Etapa01.md`.
- **Pull Request:** adiado; a branch foi mantida para novos commits.

**Resultado verificado no histórico Git:**

- `34b011c` (10:13): `prompts/Etapa01.md`, 98 linhas.
- `236f3fa` (10:20): PRD, SPEC e AGENTS, 481 linhas acrescentadas sobre os arquivos vazios da `main`; corresponde à **v1.1**.
- Avisos LF/CRLF no `git add`: sem efeito no conteúdo.

**Observações:**

- A IA tratou o arquivo como "o primeiro prompt", mas ele é o **prompt da v1.1** (interação 4).
- `b5cf686` (11:17, v1.2) **não aparece na transcrição**: commit feito fora dessa conversa.

### Interação 9 — Primeira consolidação dos registros (assistente revisor)

**Pedido do solicitante:** unir `etapa_01_planejamento.md`, `etapa_01_revisao_documentacao.md` e `etapa_01_ajustes_validacao.md` em um só registro, com todos os prompts e respostas, checklist antes e depois, separação do que teve validação humana e uma seção prioritária de decisões do time.

**Resultado:** registro v1.0, não versionado; substituído por este arquivo.

### Interação 10 — Histórico Git e comparação das três linhas (assistente revisor)

**Entrada:** log da `docs/etapa-01`; transcrição do chat de Git com capturas; cópia local do repositório com as quatro branches.

**Pedido do solicitante (literal), depois da primeira leitura:**

> Era para ter esperado eu encaminhar o arquivo, segue para novo raciocinio

**Achados da IA:**

- Existem três linhas paralelas (seção 3.1); a `feat/radar-v1.2` já está em Gold.
- A D2 foi testada e descartada na `feat` (seção 2.3).
- Das quatro contribuições inicialmente vistas como exclusivas, duas são convergentes (controle de execução e mês fechado).
- A T7 e a natureza da SGS 10813 já foram resolvidas na `feat`.
- Mapa de commits: `236f3fa` = v1.1 e `b5cf686` = v1.2, conferido pela versão escrita nos arquivos.

**Decisão humana (literal):**

> 1. conhecia, esta primeira etapa serve para situar o time e ajustar a rota para uma única versão. Ou seja, todas as ideias serão consideradas, mescladas caso necessário e revisadas.
> 2. siga a proposta atual da nossa branch docs/etapa-01

**Efeito:** o registro passa a ser insumo da fusão, e o nome segue o padrão `etapa_01_*` da SPEC desta linha.

### Interação 11 — Incorporação das validações de API testadas (assistente revisor)

**Prompt do solicitante (literal):**

> Ajuste os arquivos para incluir a solução já testada em: 5. Duas pendências nossas que a feat já resolveu na prática — T7, população do Censo por API. A feat usa o agregado 4714 (população e área, 2022), testado: uma chamada, cerca de 14 s. Item 4 da Etapa 2. A série 10813 do Banco Central é cotação de compra, e a série da Selic (432) traz datas futuras. As duas coisas foram confirmadas em teste real.

**Resposta da IA:** PRD, SPEC e AGENTS v1.3 a partir de `b5cf686`, só com os itens pedidos (E1–E4 da seção 4.3).

**Pontos devolvidos ao time:**

- A consulta do Censo passou de "lista de municípios de SP" para "país inteiro numa chamada", porque foi isso que o teste comprovou.
- Área e densidade ficam só na Bronze (dependem de F5).
- As datas futuras da Selic eram um **problema novo**, não uma pendência; por isso a SPEC ganhou um teste.

**Validação por IA:** contagem de pendências antes e depois; nenhuma referência restante a "compra ou venda" ou a `agregado_censo`.

**Decisão humana:** ⬜ pendente (T4).

### Interação 12 — Montagem deste registro (assistente revisor)

**Prompt do solicitante (literal):** "ok" (aprovação da estrutura proposta), seguido de "monte o etapa_01_registro_ia".

**Resultado:** este arquivo. Inclui a comparação das três linhas, o mapa de commits, a coluna de commit no checklist e o prompt integral da interação 6.

---

## 7. Mapa de commits (`docs/etapa-01`)

| SHA | Data | Mensagem | Conteúdo | Versão |
|---|---|---|---|---|
| `878c3e4` | 10/12/2026 19:48 (−04) | `chore: estrutura inicial do projeto` | Estrutura e arquivos vazios (`main`, por diunkz) | — |
| `34b011c` | 14/12/2026 10:13 | `docs: adiciona prompt da etapa 01` | `prompts/Etapa01.md` = prompt da interação 4 | — |
| `236f3fa` | 14/12/2026 10:20 | `docs: atualiza documentacao da etapa 01` | PRD, SPEC e AGENTS | **v1.1** |
| `b5cf686` | 14/12/2026 11:17 | `docs: atualiza documentacao da etapa 01` | PRD, SPEC e AGENTS (29 inserções, 30 remoções) | **v1.2** |
| ⬜ | — | `docs: incorpora validacoes de api testadas na feat/radar-v1.2` | PRD, SPEC e AGENTS | v1.3 |
| ⬜ | — | `docs: adiciona registro de ia da etapa 01` | Este arquivo | — |

> `236f3fa` e `b5cf686` têm a **mesma mensagem**. Nos próximos commits, citar a versão na mensagem (ex.: `docs: aplica ajustes v1.2 da etapa 01`).
> O SHA de um commit não pode constar no próprio commit: preencher as linhas ⬜ na descrição do PR ou num commit posterior.

---

## 8. Modelo para as próximas interações

Copiar este bloco ao fim da seção 6 a cada nova rodada e atualizar as seções 1, 3.2, 4 e 7.

```markdown
### Interação N — [título] ([ferramenta])

**Prompt:** [integral, dentro de <details> se for longo]
**Resposta da IA:** [integral ou síntese + anexo]
**Validação por IA:** [o que foi conferido e o resultado]
**Decisão humana:** [quem decidiu o quê] — ou "pendente (ver seção 1)"
**Versões afetadas:** [arquivo vX → vY]
**Commit:** [SHA ou ⬜]
```

---

## Histórico deste registro

- **v1.0 — 14/12/2026:** consolida os três registros da Etapa 1 (`etapa_01_planejamento.md`, `etapa_01_revisao_documentacao.md`, `etapa_01_ajustes_validacao.md`); não versionada.
- **v1.1 — 14/12/2026:**
  - reposiciona o registro como insumo da fusão das três linhas (seções 1.1, 2 e 3.1);
  - acrescenta o mapa de commits e a coluna de commit no checklist;
  - corrige a identificação de `prompts/Etapa01.md` (prompt da v1.1, não o primeiro prompt);
  - marca a A1 como divergente;
  - reabre a D2 por evidência da `feat`;
  - resolve a T7;
  - inclui as interações 8 a 12 e a v1.3 dos documentos.
