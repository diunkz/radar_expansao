# 💊 Radar de Expansão — Rede de Farmácias

> **Onde a Vitalis Farma deve abrir as próximas 5 lojas — e se é hora de expandir.**
> Lakehouse (bronze → silver → gold) com dados oficiais do **IBGE** e do **Banco Central**, feito para se atualizar sozinho com o **n8n** e ser lido num **dashboard Streamlit**.
> Projeto Integrador 2 — Data Challenge Xperiun · Fase 2 (T01) · Consultoria fictícia **Bússola Pública**.

### Onde estamos (13/12/2026)
| Entrega | Situação |
|---|---|
| Dados, ranking e semáforo (T01 a T08) | ✅ no banco de testes |
| 🔗 App publicado | ⏳ pendente (T13 a T17) |
| Atualização semanal com n8n | ⏳ pendente (T09 e T11) |
| Banco oficial | ⏳ pendente (T12) |
| 🎞️ Pitch de 6 slides | ⏳ pendente (T18 e T20) |

➡️ **Pressa?** Vá direto para as [respostas](#4-resultado).

---

## 1. O problema
Redes de farmácia escolhem novas praças **no feeling**. Os dados para decidir melhor são públicos (IBGE e BCB), mas estão espalhados, em formatos e periodicidades diferentes, sem histórico. O Radar transforma esses dados em **um ranking explicável de cidades** e num **semáforo de momento econômico**.

## 2. O cliente
**Vitalis Farma** (fictícia): rede com lojas na capital paulista e na Grande São Paulo que quer abrir **5 lojas em 2027** em **cidades médias (50–500 mil hab.) fora das capitais e da região onde já atua**. Detalhes, perguntas de negócio e critérios: [`prd.md`](prd.md).

## 3. Como o ranking funciona (resumo)
A Vitalis é uma **farmácia de proximidade** (genéricos, uso contínuo, muitos cupons por dia), então volume e crescimento pesam mais que renda alta.

| Critério | Peso | Dado |
|---|---|---|
| Crescimento populacional (Censo 2022 → estimativa mais recente) | 30% | IBGE 4714 + 6579 |
| Envelhecimento (% 60+) | 20% | IBGE Censo 2022 (9514) |
| Poder de compra (renda mensal por pessoa das famílias, Censo 2022) | 20% | IBGE 10295 |
| Densidade (hab./km²) | 15% | IBGE 4714 (área) + 6579 |
| Escala (população) | 15% | IBGE 6579 |

Cada critério vira nota de 0 a 100 pela posição entre as cidades elegíveis; a nota base é a média ponderada. **Cidade onde a população cresce mais rápido que a economia (PIB real) recebe ⚠️ e perde 10% da nota** (diluição de renda). Onde o PIB por habitante é muito maior que o da cidade típica do estado (sinal de petróleo, mineração ou porto), o app mostra ℹ️ **PIB atípico**: o alerta é menos confiável ali. Selic, câmbio, IPCA e **margem farma** (IPCA de produtos farmacêuticos × IPCA geral) formam o semáforo "acelerar ou segurar o caixa". O semáforo também define quantas lojas abrir agora. O **Top 5 recomendado** desce o ranking e pega no máximo 1 cidade por região imediata do IBGE, sem mudar a nota de ninguém. No app (pendente), um **simulador** vai comparar o perfil oficial com pesos iguais e com uma farmácia premium.

O raciocínio de negócio (a partir do Datacast do desafio) está em [`docs/negocio/`](docs/negocio/).

## 4. Resultado
> Números da camada gold no banco de testes (`dev`), em 13/12/2026. População: estimativa de 2026. PIB: 2023. Idade e renda: Censo 2022. Semáforo: novembro de 2026. Serão conferidos de novo no banco oficial (T12).

### O que recomendamos
**Momento: Neutro. Abrir 2 lojas do plano de 2027, Balneário Camboriú-SC e Volta Redonda-RJ, e reavaliar no 2º semestre de 2027.** Os juros caíram, mas a inflação passou do teto da meta, e os preços em geral (nosso sinal de custo) sobem mais que o preço do remédio.

O semáforo diz **quantas** lojas ter, e a lista diz **quais**. O número é o total do plano de 2027 e conta as lojas já abertas:

| Leitura | Total de lojas do plano 2027 |
|---|---|
| 🟢 Favorável por 2 meses seguidos | 5 |
| 🟢 Favorável no 1º mês | 2, até a próxima leitura confirmar |
| 🟡 **Neutro (hoje)** | **2, e reavaliar no 2º semestre de 2027** |
| 🔴 Cautela | No máximo 1 (a 1ª da lista), ou nenhuma: segurar o caixa. Se já abriu alguma, não abrir outra agora |

**Top 5 recomendado para 2027**, com no máximo 1 cidade por região imediata do IBGE, para reduzir o risco de duas lojas disputarem o mesmo cliente:

| Ordem | Cidade | Nota | Posição no ranking | Cresce por ano | Por quê |
|---|---|---|---|---|---|
| 1ª | **Balneário Camboriú-SC** | 90,6 | 1º | 2,7% | Famílias com R$ 3.584 por pessoa ao mês (nota 99,8) e 3.418 hab./km² (nota 98,7) |
| 2ª | **Volta Redonda-RJ** | 83,4 | 2º | 1,7% | 21,2% da população com 60 anos ou mais (nota 97,0) e 1.538 hab./km² (nota 94,7) |
| 3ª | **Blumenau-SC** | 82,0 | 3º | 2,0% | Famílias com R$ 2.634 por pessoa ao mês (nota 98,7) e 390 mil habitantes (nota 97,7) |
| 4ª | **Maricá-RJ** ℹ️ | 80,4 | 5º | 1,9% | 19,2% com 60 anos ou mais (nota 88,6) e 588 hab./km² (nota 86,1). PIB atípico: aqui, não ter o aviso de diluição não é garantia; confira antes de decidir |
| 5ª | **Maringá-PR** | 79,4 | 7º | 1,4% | Famílias com R$ 2.647 por pessoa ao mês (nota 98,8) e 433 mil habitantes (nota 98,8). Atenção: o crescimento fica no meio do grupo (nota 49,7) |

Itajaí-SC (4º) e Itapema-SC (6º) foram puladas porque são da mesma região imediata de Balneário Camboriú. Elas continuam no ranking, com a mesma nota.

### Quanto a recomendação depende dos pesos
**Quatro das cinco cidades são recomendadas com os nossos pesos e também com pesos iguais:** Balneário Camboriú, Volta Redonda, Blumenau e Maringá. **A vaga menos firme é a de Maricá:** com pesos iguais, ela passa para Jundiaí-SP. As duas têm PIB atípico, então vale comparar as duas em campo antes de assinar contrato.

**Já o ranking completo é sensível aos pesos.** Demos 20% a cada critério, e só **6 das 10** primeiras continuaram no Top 10. A nossa régua ([`prd.md`](prd.md) §5.5) pede 7 para chamar o ranking de estável.

| | Cidades |
|---|---|
| **Ficam** no Top 10 | Balneário Camboriú, Volta Redonda, Blumenau, Itajaí, Maricá e Maringá |
| **Saem** | Itapema (6º → 21º), Chapecó (8º → 16º), Palhoça (9º → 19º) e Brusque (10º → 23º) |
| **Entram** | Jundiaí (15º → 5º), Americana (21º → 7º), Praia Grande (16º → 8º) e Indaiatuba (18º → 10º), todas de SP |

- **Por que mudam:** no teste, o crescimento cai de 30% para 20%, e densidade e tamanho sobem de 15% para 20%. As quatro que saem têm no crescimento uma das suas maiores notas (94 a 99) e perdem pontos. As quatro que entram crescem menos (notas de 37 a 58), mas são densas e grandes (notas de 89 a 100), e ganham.
- **Por que não mudamos os pesos:** eles vêm do negócio. A Vitalis quer cidade que cresce, onde há cliente novo. Ajustar o peso até o teste passar esconderia a incerteza.
- **Outro teste, com os nossos pesos e sem o desconto por diluição:** 8 das 10 continuam. Entrariam São José-SC e Nova Lima-MG, que têm o aviso de diluição, no lugar de Palhoça e Brusque.

### Respostas às perguntas do PRD
✅ respondida · 🟨 respondida em parte: o resto depende de uma tela do app. As 13 perguntas já têm os dados na gold.

| | Pergunta | Resposta | Status |
|---|---|---|---|
| **P1** | Quais os melhores municípios para 5 lojas em 2027? | O Top 5 acima. A primeira de cada estado com mais cidades no páreo: Jundiaí (SP, 15º, PIB atípico), Lagoa Santa (MG, 20º), Canoas (RS, 73º), Lauro de Freitas (BA, 74º, com aviso de diluição: sem o desconto, seria a 26ª) e Castanhal (PA, 190º) | ✅ no país · 🟨 Top 5 de cada estado: tela Ranking (T14) |
| **P2** | Quais os 10 de maior potencial num estado? | Em SP: Jundiaí (PIB atípico), Praia Grande, Indaiatuba, Americana, Atibaia, Valinhos, Araraquara, São Carlos, Rio Claro e Presidente Prudente | 🟨 Outros estados e regiões: filtros do app (T14) |
| **P3** | Quais mais cresceram em população desde o Censo 2022? | Barra Velha-SC (+20,9%), Canaã dos Carajás-PA (+19,8%), Araquari-SC (+19,1%), Lucas do Rio Verde-MT (+18,5%) e Sinop-MT (+17,9%). Nenhuma está no Top 50: crescer não basta. Barra Velha, a que mais cresceu, tem aviso de diluição: a população sobe 4,9% ao ano e a economia, 1,4% | ✅ |
| **P4** | Quais têm mais idosos (60+)? | Santos-SP (25,3%), Cachoeira do Sul-RS (23,6%), Canguçu-RS (23,0%), Santiago-RS (23,0%) e Mongaguá-SP (22,8%). O Brasil tem 15,8% | ✅ |
| **P5** | Quais têm PIB per capita acima da média do estado? | 325 das 607 elegíveis. As maiores são Extrema-MG (10,7 vezes a média), Paulínia-SP (10,4), Saquarema-RJ (9,8), Maricá-RJ (9,1) e Ipojuca-PE (9,0). PIB alto não é família com dinheiro: em Ipojuca, a renda é de R$ 830 por pessoa ao mês | 🟨 Lista completa: tela Município (T14) |
| **P6** | Qual região concentra mais cidades no Top 50? | Sudeste, com 28. Depois Sul (20) e Nordeste (2). Em proporção, o Sul se destaca: 17% das elegíveis (20 de 115), contra 13% no Sudeste (28 de 208) | ✅ |
| **P7** | Por que uma cidade ficou nessa posição? | Pelas cinco notas. Balneário Camboriú: crescimento 91,7, idosos 83,7, renda 99,8, densidade 98,7 e escala 77,4. Com os pesos 30/20/20/15/15, dá 90,6 | 🟨 Qualquer outra cidade: tela Município (T14) |
| **P8** | Onde a população cresce mais rápido que a economia? | Em 100 das 607 elegíveis (16,5%), e nenhuma está no Top 10. O desconto de 10% tirou São José-SC (do 2º para o 17º lugar) e Nova Lima-MG (do 7º para o 31º) | 🟨 Lista completa: tela Ranking (T14) |
| **P9** | O ranking muda para uma farmácia premium? | Sim. Saem 4 das 10: Volta Redonda (2º → 13º), Maricá (5º → 27º), Palhoça e Brusque. Entram Jundiaí, Indaiatuba, Criciúma e Americana. Com o mesmo limite por região, o Top 5 premium seria Balneário Camboriú, Blumenau, Maringá, Jundiaí e Chapecó | ✅ Outros pesos: Simulador (T15) |
| **P10** | A Selic subiu ou caiu em 12 meses? | Caiu de 15,00% para 13,75% ao ano (−1,25 p.p.). Financiar ficou um pouco mais barato, mas o juro ainda é alto | ✅ |
| **P11** | A inflação acelera? O custo sobe mais que o preço do remédio? | A geral acelera: de 4,22% em agosto para 4,82% em novembro, em 12 meses, acima do teto da meta (4,5%). A dos remédios desacelera: de 4,26% para 3,34%. Sim, pelo nosso sinal de custo (a inflação geral), o custo sobe 1,48 p.p. a mais que o preço do remédio | ✅ |
| **P12** | O dólar subiu em 12 meses? | Sim, 6,1%: média de R$ 5,66 em novembro de 2026, contra R$ 5,34 um ano antes. A alta veio em um mês: em outubro, o dólar ainda estava 4,8% abaixo do ano anterior | ✅ |
| **P13** | Expandir agora ou segurar o caixa? | **Neutro** (soma 0): juros 🟢, inflação 🔴, câmbio 🟡, margem 🟡. Ter 2 lojas no total, contando as já abertas: as 2 primeiras da lista. Reavaliar no 2º semestre de 2027. Se a inflação voltar a 4,5% ou menos e os outros sinais não mudarem, a leitura passa a Favorável. Se ela se repetir no mês seguinte, o ritmo sobe para as 5 lojas do plano, contando as já abertas. Cautela vale na hora | ✅ |

## 5. Arquitetura
```
IBGE / BCB ──► Python (backfill) | n8n (incremental, semanal) ──► bronze (JSON íntegro)
          ──► silver (modelo estrela) ──► gold (ranking, indicadores, macro) ──► Streamlit
```
Diagrama completo, modelo de dados e regras: [`spec.md`](spec.md). Códigos e pegadinhas das APIs: [`docs/REFERENCIA_APIS.md`](docs/REFERENCIA_APIS.md).

## 6. Prints
⏳ Pendentes: telas Ranking, Município e Cenário econômico (T14 e T16) e execução do n8n (T11).

## 7. Como rodar
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # preencha DEV_ e/ou OFICIAL_; SUPABASE_ALVO=dev
python -m src.comum.testar_conexao                  # mostra o alvo e a versão do Postgres
python -m src.banco.migrar                          # migrations idempotentes (schemas, tabelas, views, funções)
python -m src.pipeline --modo backfill              # carga completa
python -m src.transformacao.executar                # refaz silver e gold sem chamar as APIs
python -m src.transformacao.validacoes              # checagens de qualidade
```
⏳ Ainda não funcionam: `python -m src.pipeline --modo incremental` (só o que é novo, T09) e `streamlit run src/app/app.py` (T13).

Automação (pendente, T11): importe `n8n/radar_expansao_semanal.json` no n8n, configure a credencial Postgres (pooler do Supabase) e ative o agendamento (segunda, 06:30).

### Trocar do banco de testes para o oficial
O código não conhece nenhum projeto Supabase: o alvo vem de `SUPABASE_ALVO` (`dev` ou `oficial`). Resumo (detalhes em [`docs/AMBIENTES.md`](docs/AMBIENTES.md)):
1. Preencher o bloco `OFICIAL_` do `.env` e testar: `python -m src.comum.testar_conexao --alvo oficial`.
2. `python -m src.banco.migrar --alvo oficial --confirmar-oficial` (só aplica o que falta).
3. No painel do oficial: `alter role app_leitura with password '...'`.
4. `python -m src.pipeline --modo backfill --alvo oficial --confirmar-oficial` e validações.
5. n8n: editar a credencial **Supabase Radar**. Streamlit Cloud: `alvo = "oficial"` + `[connections.oficial]` nos *Secrets*.

## 8. Rastreabilidade (gold → bronze)
Toda linha de fato da silver guarda o `bronze_id` do JSON de origem. Query de exemplo em [`spec.md` §9](spec.md).

## 9. Como eu usei IA neste projeto
> `<preencher com fatos — sugestão de roteiro:>`
- **Planejamento primeiro**: `prd.md`, `spec.md` e `agents.md` escritos com Claude e revisados pelo squad antes de qualquer código (ver histórico de commits).
- **Regras para a IA**: `agents.md` (importado pelo `CLAUDE.md`) define o que a IA sempre/nunca faz; `.claude/settings.json` impede a IA de ler o `.env`.
- **Conhecimento de negócio**: o Datacast foi transcrito, conferido em duas transcrições e virou 14 princípios em `docs/negocio/`; o subagente `analista-negocio-farma` (`.claude/agents/`) revisou ranking, textos do app e pitch contra esses princípios.
- **Método (SDD leve + harness)**: `prd.md` → `spec.md` → [`docs/TAREFAS.md`](docs/TAREFAS.md) (tarefas com critério de aceite). No Claude Code, `/tarefa Tnn` segue plano → ok humano → código → `/validar` (ruff + pytest + checagens) → revisão por subagentes (`revisor-dados-sql`, `designer-ux-dataviz`, `analista-negocio-farma`). Hooks bloqueiam segredos, push na main e escrita destrutiva na bronze. Ver [`docs/COMO_TRABALHAMOS.md`](docs/COMO_TRABALHAMOS.md).
- **Construção**: Claude Code implementou cada tarefa a partir de prompts registrados em [`prompts/`](prompts/), sempre com plano aprovado antes do código.
- **Revisão humana**: `<exemplos reais do que corrigimos>`
- **O que a IA acelerou / onde errou**: `<preencher>`

## 10. Limitações e próximos passos
- Sem dado de concorrência (nº de farmácias) nas fontes → próximo passo: CNPJ/Receita (CNAE 4771-7/01), ANVISA/CNES.
- A renda das famílias é de 2022 e é uma média → próximo passo: emprego formal e salários (RAIS, Caged).
- Cobertura de planos de saúde (ANS) como novo critério.
- Mapa por município (API de malhas do IBGE).

## 11. Onde está cada documento
| Documento | Conteúdo |
|---|---|
| [`prd.md`](prd.md) · [`spec.md`](spec.md) | O quê e por quê · como |
| [`docs/DESAFIO_COMPLETO.md`](docs/DESAFIO_COMPLETO.md) | Enunciado destrinchado e critérios de avaliação |
| [`docs/PLANO_EXECUCAO.md`](docs/PLANO_EXECUCAO.md) · [`docs/TAREFAS.md`](docs/TAREFAS.md) | Cronograma · tarefas com critério de aceite |
| [`docs/REFERENCIA_APIS.md`](docs/REFERENCIA_APIS.md) · [`notebooks/`](notebooks/) | Códigos e pegadinhas das APIs · exploração com as respostas reais |
| [`docs/negocio/`](docs/negocio/) | Princípios de negócio, citações e transcrição do Datacast |
| [`docs/AMBIENTES.md`](docs/AMBIENTES.md) · [`docs/DESIGN_APP.md`](docs/DESIGN_APP.md) | Bancos dev e oficial · visual do app |
| [`docs/PITCH_6_SLIDES.md`](docs/PITCH_6_SLIDES.md) | Roteiro da apresentação |
| [`agents.md`](agents.md) · [`prompts/`](prompts/) | Regras da casa para a IA e mapa completo (§12) · registro do processo com IA |

## 12. Squad
`<nomes e papéis>`
