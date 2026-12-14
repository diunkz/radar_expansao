# Backlog de tarefas (SDD) — Radar de Expansão

> Cada tarefa implementa **uma seção do spec** e só fica ✅ quando o **critério de aceite** passa (`/validar`) e o revisor indicado opinou.
> Fluxo: `/tarefa T07` → plano → ok → código → `/validar` → revisor → commit → `/registrar-prompt` → marcar aqui.
> Status: ⬜ a fazer · 🟨 em andamento (pôr o nome) · ✅ pronto (pôr o hash do commit).
> Dia = coluna do `docs/PLANO_EXECUCAO.md`. Depende = tarefas que precisam estar ✅ antes.

| ID | Dia | Tarefa | Spec | Depende | Critério de aceite | Revisor | Status |
|---|---|---|---|---|---|---|---|
| T01 | D2 | Esqueleto + config por alvo + conexão | §13, `docs/AMBIENTES.md` §1 | — | `python -m src.comum.testar_conexao` mostra `ALVO: dev` e a versão do Postgres; com bloco `OFICIAL_` vazio e `--alvo oficial`, erro claro; `pytest` testa `url_banco` (senha com `@` e `#` é codificada) | dados-sql | ✅ `daf516a` |
| T02 | D2 | Migrations V001–V004 + R11/R12/R90 + `migrar.py` | §4, `AMBIENTES.md` §2 | T01 | 2ª execução de `migrar` não aplica nada; `--status` limpo; editar uma `V` aplicada → erro de checksum; Q5 passa (pesos e penalidade v1.2) | dados-sql | ✅ `3393a8b` |
| T03 | D2 | Cliente IBGE + gravação na bronze | §3.1, §3.3, §4.1 | T02 | 6579/2026, 5938/2023 e 4714/2022 na bronze; rodar de novo = 0 linhas novas; teste do fallback por UF com mock | dados-sql | ✅ `2e7ea0f` |
| T04 | D2 | Notebook de exploração das APIs (Etapa 2) | §3, `REFERENCIA_APIS.md` | — | Notebook mostra estrutura do JSON, valores especiais (`...`, `-`), 4714 (vars 93/6318/614) e o HTTP 500 do `all × N6[all]` | — | ✅ `c74afb5` |
| T05 | D3 | Cliente BCB + backfill completo | §3.2, §3 | T03 | Backfill sem erro; contagem por fonte/agregado/série; rodar de novo não duplica | dados-sql | ✅ `2986e8e` |
| T06 | D3 | Silver: views + `fn_carregar_silver` | §4.2, §5 | T05 | Q1, Q2, Q3, Q8, Q10 ✅; 3 municípios de exemplo com todos os indicadores | dados-sql | ✅ `542596d` |
| T07 | D4 | Gold: indicadores, ranking (penalidade), macro, momento | §4.3, §6 | T06 | Q1–Q16 ✅; Top 10 com `nota_base`, alerta e `nota_final`; robustez e efeito da penalidade impressos | dados-sql | ✅ `d19a5f6` |
| T08 | D4 | Revisão de negócio do ranking (Prompt 6b) | PRD §5 | T07 | Veredito do subagente registrado; squad decide e, se mudar peso/fator, PRD → spec → seed (nova `versao`) | negócio | ✅ `d84ed03` |
| T09 | D4 | Incremental Python | §7 | T07 | Logo após o backfill: 0 chamadas de dados ao IBGE (só `/periodos`), nada duplicado | dados-sql | ⬜ |
| T10 | D4 | Testes das regras críticas | §5.3, §6.2 | T07 | `pytest` cobre: parse de valores especiais, lote/fallback, percentil, penalidade (nota × 0,90 só com alerta), sinal de margem | dados-sql | ⬜ |
| T11 | D2→D5 | n8n: credencial + gravação teste (D2) → workflow completo (D5) | §11 | T02 (D2), T09 (D5) | Print verde em `docs/img/n8n_execucao_ok.png`; JSON exportado sem segredos; workflow ativo | dados-sql | 🟨 parte 1 ✅ `530592d` (13/12, no dev: 1ª execução = 1 linha nova, 2ª = 0); falta a parte 2, no D5 |
| T12 | D5 | Troca para o banco oficial | `AMBIENTES.md` §3 | T07, T09 | `migrar --alvo oficial --status` limpo; Q1–Q17 ✅ no oficial; n8n e app apontando para o oficial | dados-sql | ⬜ |
| T13 | D3 | App: esqueleto, tema e componentes com dados fictícios | §12, `DESIGN_APP.md` | — | `streamlit run` abre as 5 páginas com dados fictícios no formato da gold; tema aplicado; sem import de `src/ingestao`/`src/transformacao` | ux | ⬜ |
| T14 | D5 | App: Ranking + Município ligados na gold | §12 | T07, T13 | Teste dos 30 s com alguém de fora; frase "por quê" segue o spec §12 | ux + negócio | ⬜ |
| T15 | D6 | App: Simulador (3 perfis, sliders, com/sem penalidade) | §12, PRD §5.5 | T14 | Trocar Proximidade → Premium mostra entradas/saídas do Top 10 e o slope chart; chave da penalidade funciona | ux + negócio | ⬜ |
| T16 | D6 | App: Cenário econômico + Como calculamos | §12, PRD §5.6 | T14 | Semáforo com 4 sinais e texto; em Cautela diz "segurar o caixa"; metodologia lida da gold | ux + negócio | ⬜ |
| T17 | D6 | Deploy no Streamlit Cloud | §12 | T12, T16 | Link público abre em < 5 s (cache), lendo o oficial | ux | ⬜ |
| T19 | D6 | App: página "A história do Radar" (ranking ingênuo × calibrado), gerada da gold | §12 (escrever antes), PRD §5 | T14 | Detalhes abaixo. Os dois Top 10 saem da gold, sem cidade nem número fixo no código; quem é de fora explica em 30 s por que o topo mudou | ux + negócio | ⬜ |
| T20 | D7 | `src/pitch/gerar_pitch.py`: 6 slides `.pptx` a partir da gold | `docs/PITCH_6_SLIDES.md` | T12, T19 | Detalhes abaixo. Um comando gera os 6 slides; todo número do slide 4 bate com a gold do oficial | negócio + ux | ⬜ |
| T18 | D7 | README, prints e pitch | README, `docs/PITCH_6_SLIDES.md` | T17, T20 | `/checar-aderencia` sem ❌; citações conferidas e ouvidas | negócio + ux | ⬜ |

## Veredito da T08 (13/12, PRD v1.3)
- **Negócio (`analista-negocio-farma`):** "faz sentido com ajustes de texto", já aplicados. **Dados (`revisor-dados-sql`):** ajustes pequenos, já aplicados; as checagens agora pegam renda trocada, lista de região incompleta, aviso errado e ranking de outra versão.
- **Ranking sensível aos pesos:** com pesos iguais ficam 6 das 10, entre elas as 5 primeiras.
- **Concentração, decidida em 13/12 (PRD v1.4 §5.7):** 7 das 10 são de Santa Catarina, e Balneário Camboriú, Itajaí e Itapema são vizinhas. Sem limite na nota nem por estado; o **Top 5 recomendado** pega no máximo 1 cidade por região imediata. Já está na gold (`posicao_recomendada`) e na checagem Q17.
- **Pendente:** rodar o pipeline completo desde as APIs. O Banco Central respondeu 502 e 503 durante a T07 e a T08.
- **Quando o ritmo muda (PRD v1.6 §5.6), feito em 13/12:** a gold compara com `leitura_mes_anterior` e só libera as 5 lojas no 2º mês Favorável seguido. A Q17 refaz as duas leituras.

## Atenção: achados das revisões da T06 e da T07 para as próximas tarefas
- **T09 e T11 — ano pela metade:** a marca d'água é `max(ano)`. Se um período novo entrar sem algumas UFs, o incremental acha que já tem o ano e nunca completa. Sugestão: só contar ano completo. Muda o spec §7.
- **T09 e T11 — formato do IPCA:** `vw_ultimo_periodo` devolve `2026-11-01` e a API usa `202611`. Comparados como texto, todo mês de 2026 pareceria novo. Muda o spec §7.
- **T11 — resposta ruim na bronze:** o n8n grava direto. Validar que a resposta é uma lista não vazia antes de gravar, senão a silver trava e a linha não pode ser apagada.
- **T11 — trava antes da gold:** no Python, a gold só é recarregada se as checagens da silver passarem. O n8n chama as duas funções seguidas e não tem essa trava: um PIB pela metade tiraria cidades do ranking na tela. Sugestão: pôr as checagens mínimas numa função SQL que os dois chamem. Muda o spec §11.
- **T10 e T15 — arredondamento:** usar `Decimal` e arredondar o meio para cima, como o banco (spec §6.2).
- **T09 — município novo:** localidades só vêm no backfill. Buscar de novo quando houver ano novo.

## Plano das tarefas novas (só planejado, nada implementado)
### T19 — Página "A história do Radar"
- **Mensagem:** "Olhar só crescimento e PIB leva a outra lista de cidades." Mostra em três passos o que muda: renda das famílias no lugar do PIB, densidade e idosos, desconto por diluição.
- **Ranking ingênuo, decidido em 13/12 (PRD §5.8):** metade nota de crescimento da população, metade nota de PIB per capita, entre as mesmas cidades elegíveis, sem penalidade. A página diz que é um contraexemplo, não o método de alguém.
- **Dados:** só `gold.ranking_expansao` e `gold.metodologia_ranking`. O app calcula a posição ingênua a partir de `cresc_pop_aa_pct` e `pib_per_capita_reais`; nenhuma tabela nova. Responde P7 e P8.
- **Viabilidade, conferida no dev em 13/12 (só para planejar, não copiar para a tela):** o 1º do ingênuo é Araquari-SC, 294º no calibrado; o 2º é Canaã dos Carajás-PA, 316º, com renda de R$ 1.364 por pessoa ao mês. Só Itajaí-SC está nos dois Top 10.
- **Tela:** slope chart ingênuo → calibrado (mesmo componente do Simulador, T15), três cartões de "o que mudou" com uma cidade de exemplo escolhida pela regra "maior queda", e a frase final com o Top 5 recomendado.
- **Arquivos:** `src/app/paginas/historia.py` e uma função pura para o ranking ingênuo, com testes: empate, município sem PIB, e nenhum nome de cidade no código.
- **Antes de codar:** incluir a página no `spec.md` §12 e no `docs/DESIGN_APP.md` §3.
- **Cuidados:** PN-01, PN-06, PN-12. Citação só de `docs/negocio/datacast_citacoes.md`.

### T20 — `src/pitch/gerar_pitch.py`
- **Comando:** `python -m src.pitch.gerar_pitch --alvo dev|oficial --saida docs/pitch/radar_vitalis.pptx`. Só lê a gold; imprime o alvo no início. A versão final sai do `oficial`.
- **Estrutura:** uma função por slide, na ordem do roteiro, mais `ler_gold()`, que junta o Top 5 recomendado (`posicao_recomendada`), robustez, trocas pela penalidade, avisos e semáforo. O texto fixo fica no código, igual ao roteiro; os números vêm todos da gold.
- **Slide 4:** Top 5 recomendado com nota e "por quê", estabilidade com pesos iguais, semáforo e a recomendação escolhida pela leitura (Favorável confirmado, Favorável no 1º mês, Neutro ou Cautela). Gráficos nativos do PowerPoint, para o squad poder editar.
- **Itens que não vêm da gold:** print do n8n, print do app, link e QR. Se faltar o arquivo em `docs/img/`, o slide mostra "FALTA: …" e o comando avisa.
- **Dependência nova:** `python-pptx` no `requirements.txt`, com a justificativa no commit; conferir antes a instalação no Python 3.14. A pasta `src/pitch/` entra na tabela do `agents.md` §5.
- **Testes (sem banco):** 6 slides exatos; números do slide 4 iguais aos da gold falsa; os quatro casos do semáforo (Favorável confirmado ou no 1º mês, Neutro, Cautela) mudam a recomendação; toda frase entre aspas está em `datacast_citacoes.md`; nenhum nome de cidade no código.
- **Cuidados:** 1 mensagem e 1 visual por slide, rodapé com fonte e data, visual do `docs/DESIGN_APP.md`. Gerar de novo sobrescreve edição manual: ajustes finos ficam para depois da última geração.

## Grafo de dependências
```
T01 → T02 → T03 → T05 → T06 → T07 → T08
                                 ├→ T09 → T11(D5) → T12 → T17 → T18
                                 ├→ T10
T02 → T11(D2)                    └→ T14 → T15, T16 → T17
                                          └→ T19 ─┐
T12 ─────────────────────────────────────────────┴→ T20 → T18
T13 (independente, dados fictícios) → T14
T04 (independente, só consulta as APIs) ✅
```
**Paralelo sugerido para a dupla:** Pessoa A: T01 → T02 → T03 → T05 → T06 → T07. Pessoa B: T11 (D2) → T13 → T10 (assim que T07 sair) → T14…
