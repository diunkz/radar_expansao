# Data Challenge Xperiun — Fase 2 (T01): Radar de Expansão

> **Documento de referência do squad.** Destrincha 100% do enunciado publicado na plataforma Pós Xperiun, organizado para consulta rápida.
> Lido na plataforma em **13/12/2026**. Tema do squad: **Rede de Farmácias**.
> Onde houver dúvida, o enunciado original na plataforma prevalece.

---

## 0. Ficha rápida

| Item | Valor |
|---|---|
| Nome | Fase 2 (T01): Radar de Expansão — 2º Projeto Integrador |
| Proposta (1 linha) | Construir **com IA** um **Lakehouse** que cruza dados do **IBGE** e do **Banco Central** para responder **onde abrir a próxima unidade** |
| Início | 18/11/2026 |
| **Data final de entrega** | **20/12/2026** (em 13/12 a plataforma mostrava "Restam 8 dias") |
| Botão de entrega | "REALIZAR ENTREGA!" na página do desafio |
| Cliente do squad | **Rede de farmácias** (escolha livre; outros squads podem escolher o mesmo tema → nossos docs precisam ser específicos) |
| Stack exigida/sugerida | Python + `requests` · PostgreSQL (Supabase recomendado; Neon/Railway alternativas) com schemas `bronze`, `silver`, `gold` · n8n · Streamlit (deploy no Streamlit Cloud) · GitHub |
| Material de apoio | Pasta "Fase 02: Radar de Expansão" no Google Drive com **1 arquivo: `Datacast.m4a` (áudio, 13,8 MB, ~20 min, de 18/nov)**. O botão "DOWNLOAD" da seção *Base de Dados* aponta para a mesma pasta. ✅ **Transcrito e revisado** em `docs/negocio/datacast_transcricao.md`; citações conferidas em `docs/negocio/datacast_citacoes.md`; o que importa para o projeto está no §11 deste arquivo. |

---

## 1. O problema de negócio (o "porquê")

- Toda rede que cresce enfrenta a pergunta: **onde abrir a próxima unidade?**
- Exemplos do enunciado: *a farmácia que quer sair da capital*; a academia que quer chegar ao interior; a franquia de alimentação que precisa escolher 5 cidades para o próximo ano.
- Hoje a decisão é tomada **no feeling** ("aquela cidade parece crescer", "um conhecido disse que tem movimento", "o concorrente abriu, então deve ser bom").
- Os dados para responder **existem, são públicos, gratuitos e via API**:
  - **IBGE**: população, PIB e indicadores dos municípios do Brasil (o enunciado fala em 5.570; a API hoje retorna **5.571** — ver `docs/REFERENCIA_APIS.md`).
  - **Banco Central**: juros, câmbio e inflação, atualizados diariamente.
- Frase-chave: **"O problema não é falta de dados e sim a falta de engenharia de dados."**
- Quem captura, organiza em camadas, cruza e entrega resposta clara tem "vantagem absurda".

### Diferença em relação ao Projeto 1
- O projeto deve ser construído **usando IA como parceira de desenvolvimento**, como os times de dados mais avançados: **planejamento documentado, regras claras para a IA e um processo auditável**.

### Antes de começar (recomendação do enunciado)
- Reservar **1 hora** para explorar as duas APIs no navegador: ver o formato da resposta e testar parâmetros.
- Links: Datacast (Drive), docs da API do IBGE, dados abertos do BCB.

---

## 2. Cenário (narrativa para o README e o pitch)

- Continuamos na **Bússola Pública**, a consultoria de inteligência do Projeto 1.
- Depois do sucesso do pipeline legislativo, o CEO pede um novo produto: **o Radar de Expansão**.
- Fala do CEO (resumo): redes de varejo e serviços querem saber onde abrir unidades; hoje decidem no achismo; ele quer um sistema que **puxe dados oficiais do IBGE e do BCB, organize tudo e entregue um ranking claro de municípios para cada cliente — e que rode sozinho**.

### O terreno (dificuldades reais citadas)
1. Dados do IBGE vêm em **JSON aninhado**, com períodos e localidades misturados na mesma estrutura.
2. A API do IBGE tem **limite de volume por requisição**: muitos anos + várias variáveis + todos os municípios numa chamada **derruba a resposta**.
3. Valores ausentes chegam como **`"-"` ou `"..."`** no lugar de número.
4. **Periodicidades diferentes**: população e PIB são anuais; juros e câmbio são diários.
5. Nada está organizado: **sem histórico, sem modelo, sem padrão**.

---

## 3. Escolha do cliente

- Opções do enunciado: farmácias, academias, franquia de alimentação, clínicas odontológicas, pet shops, escolas de idiomas — ou outra.
- **Nossa escolha: Rede de farmácias.**
- O cliente **define a pergunta de negócio e os critérios do ranking**. Dica literal do enunciado: *"Uma farmácia talvez priorize cidades médias que estão crescendo."*
- **Nós definimos os critérios e justificamos no `prd.md`.**

---

## 4. Perguntas-guia (exemplos do enunciado → adaptação para Farmácia)

| # | Pergunta-guia original | Versão Farmácia (sugerida no `prd.md`) |
|---|---|---|
| IBGE-1 | 10 municípios mais populosos do meu estado | Top 10 municípios elegíveis por estado (filtro no app) |
| IBGE-2 | Municípios que mais cresceram em população | Cidades médias que mais cresceram entre o Censo 2022 e a estimativa mais recente |
| IBGE-3 | Maior PIB per capita | Cidades médias com maior PIB per capita (proxy de poder de compra) |
| IBGE-4 | Cidades médias (100–500 mil) com PIB per capita acima da média do estado | Idem, com nossa faixa de elegibilidade |
| IBGE-5 | Região que concentra mais municípios com PIB per capita alto | Região que concentra mais municípios no Top 50 do ranking |
| MACRO-1 | Selic subiu ou caiu em 12 meses? Financiar uma unidade está mais caro? | Idem (capex de loja + capital de giro de estoque) |
| MACRO-2 | IPCA acelerando ou desacelerando? | IPCA geral **e IPCA de Produtos farmacêuticos** |
| MACRO-3 | Dólar subiu? Encarece equipamentos/produtos importados? | Impacto em insumos farmacêuticos e dermocosméticos importados |
| CROSS-1 | Se fosse abrir 5 unidades no próximo ano, quais municípios? | **Top 5 para 2027** (nacional e por estado) |
| CROSS-2 | O momento econômico favorece expandir agora ou esperar? | **Semáforo de momento** (juros, inflação, câmbio) |

> 💡 Não precisa responder todas. Escolher as que fazem sentido e **colocar no `prd.md`**.

---

## 5. A missão

**Construir um Lakehouse** com camadas **bronze, silver e gold**, alimentado por **duas APIs públicas**, **construído com IA** e entregue em um **dashboard no Streamlit**. São **8 etapas**.

### Etapa 1 — Planejamento com IA (ANTES de qualquer código)
Criar o **repositório no GitHub** e escrever **3 documentos + 1 pasta**. A IA ajuda a escrever, **mas o squad revisa tudo e é responsável pelo conteúdo**.

**`prd.md` (Product Requirements Document) — o que o cliente quer:**
- [ ] Quem é o cliente e a vertical escolhida
- [ ] Qual problema ele tem hoje
- [ ] Quais perguntas de negócio o projeto responde (ex.: "Quais 10 municípios de MG têm o maior potencial para uma nova academia?")
- [ ] Quais critérios entram no ranking **e por quê**
- [ ] O que está **dentro e fora** do escopo
- [ ] **Como saber que o projeto deu certo**

**`spec.md` (Especificação Técnica) — como vamos construir:**
- [ ] Diagrama da arquitetura (bronze → silver → gold → Streamlit)
- [ ] Endpoints e parâmetros de cada API
- [ ] Modelo das tabelas em cada camada (colunas, tipos, relacionamentos)
- [ ] Regras de transformação bronze→silver e silver→gold
- [ ] Como lidar com o limite da API do IBGE (divisão das chamadas)
- [ ] Como funciona a carga de dados novos
- [ ] Stack utilizada e como rodar o projeto

**`agents.md` (Regras da casa para a IA):**
- [ ] Estrutura de pastas e o que vai em cada uma
- [ ] Convenções de nomes (tabelas, colunas, arquivos, funções)
- [ ] O que a IA **sempre** deve fazer (ex.: ler `prd.md` e `spec.md` antes de qualquer tarefa)
- [ ] O que a IA **nunca** deve fazer (ex.: apagar dados da bronze, colocar chaves no código, alterar o modelo sem atualizar o `spec.md`)
- [ ] Padrão de mensagens de commit

**Pasta `prompts/` — registro do processo:**
- [ ] Salvar os principais prompts usados **em cada etapa**
- [ ] Para cada um: **o prompt**, **o que a IA entregou** e **o que precisou ser ajustado**

**Estrutura de repositório sugerida pelo enunciado:**
```
radar-expansao/
├── README.md
├── prd.md
├── spec.md
├── agents.md
├── prompts/
├── src/
│   ├── ingestao/
│   ├── transformacao/
│   └── app/            (Streamlit)
├── n8n/                (workflow exportado)
├── requirements.txt
├── .env.example
└── .gitignore
```
> 💡 "Quem documenta antes de codar retrabalha menos. (...) O `agents.md` não é burocracia. É o manual de instruções do seu parceiro de desenvolvimento."

### Etapa 2 — Exploração das APIs
**IBGE (`servicodados.ibge.gov.br`):**
- **Localidades** (`/api/v1/localidades`): regiões, estados e municípios com códigos → base das dimensões.
- **Agregados** (`/api/v3/agregados`): indicadores; cada tabela tem código; consulta por **variável, período e localidade**.

**Dados mínimos obrigatórios do IBGE:**
| Dado | Agregado | Variável | Observação |
|---|---|---|---|
| População residente estimada por município | **6579** | **9324** | não existe para todos os anos |
| PIB dos Municípios | **5938** | **37** | valor em **mil reais**; sai com ~2 anos de atraso |
| IPCA mensal do Brasil | **7060** | **63** | variação mensal (%) |

Exemplo do enunciado (população de todos os municípios de MG em 2024):
`https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/2024/variaveis/9324?localidades=N6[N3[31]]`

**Duas pegadinhas reais citadas:**
1. A estimativa de população **não existe para todos os anos** → consultar `/api/v3/agregados/6579/periodos`.
2. O PIB dos Municípios sai com ~2 anos de atraso → **o ano mais recente do PIB não bate com o da população**.

**BCB (`api.bcb.gov.br`) — padrão de chamada único:**
`https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

**Dados mínimos obrigatórios do BCB:**
| Dado | Série SGS |
|---|---|
| Meta da Selic | **432** |
| Taxa de câmbio do dólar | **10813** |

- Para essas séries diárias, **datas são obrigatórias** e cada chamada aceita **no máximo 10 anos**. Sem data ou com intervalo maior → erro.
- **Pode-se adicionar outros indicadores** das duas fontes se fizerem sentido para o cliente.
> 💡 Testar no navegador primeiro, depois em Python. Entender o formato antes de pensar em tabelas.

### Etapa 3 — Camada Bronze (dado bruto)
Script de ingestão em Python que:
- [ ] Faz as chamadas às duas APIs com **`requests`**
- [ ] **Divide chamadas grandes do IBGE em lotes** (ex.: um ano ou um estado por vez)
- [ ] Trata erros simples (**try/except**) para timeout ou erro da API
- [ ] Salva a resposta **exatamente como veio, sem nenhuma transformação**, no schema `bronze`

**Cada registro da bronze guarda:**
- [ ] A resposta original (**JSON inteiro em coluna `jsonb`**)
- [ ] A fonte (IBGE ou BCB)
- [ ] O endpoint e os parâmetros usados
- [ ] A data e hora da ingestão

**Onde hospedar:** Supabase (PostgreSQL gerenciado, plano gratuito) com **três schemas no mesmo banco: `bronze`, `silver`, `gold`**. Alternativas: Neon, Railway.
> 💡 "A bronze é o seu cofre. Se qualquer coisa der errado nas camadas de cima, você recomeça daqui sem chamar a API de novo."

### Etapa 4 — Camada Silver (dado tratado) — Pandas e SQL
- [ ] **Achatar** o JSON do IBGE: cada linha = localidade + período + valor
- [ ] Converter tipos (datas como data, valores como número)
- [ ] Trocar ausentes (`"-"`, `"..."`) por **nulo**
- [ ] Padronizar códigos de município, estado e região para as fontes se conectarem
- [ ] Remover duplicados
- [ ] **Modelo estrela:**
  - Dimensões: **regiões, estados, municípios, calendário**
  - Fatos: **indicadores municipais** (população, PIB) e **indicadores macroeconômicos** (Selic, câmbio, IPCA)
> 💡 "Na silver, o dado deixa de ser 'o que a API mandou' e passa a ser 'o que o negócio entende'."

### Etapa 5 — Camada Gold (pronta para consumo)
Tabelas que respondem às perguntas do `prd.md`, cada uma com **propósito claro**. **No mínimo:**
| Tabela | Conteúdo exigido |
|---|---|
| `gold.indicadores_municipio` | 1 linha por município: população, PIB, PIB per capita, crescimento da população |
| `gold.ranking_expansao` | ranking de municípios para o cliente, com **a nota de cada critério e a nota final**; critérios e pesos do `prd.md` |
| `gold.contexto_macro` | evolução **mensal** de Selic, câmbio e IPCA |
> 💡 "Se uma tabela da gold não responde nenhuma pergunta do prd.md, ela não deveria estar lá."

### Etapa 6 — Automação com n8n
- [ ] Workflow roda em **agendamento** (ex.: toda segunda-feira)
- [ ] **Verifica se há dados novos** comparando com o **último período já salvo no banco**
- [ ] **Busca apenas o que é novo** e **atualiza as três camadas**
- Pode chamar os scripts Python ou fazer as chamadas direto pelo n8n. **O importante é rodar do início ao fim sozinho.**
> 💡 O n8n tem integração nativa com Postgres e Supabase (consulta do último período direto no workflow).

### Etapa 7 — Dashboard no Streamlit
Lê **as tabelas da gold** e mostra:
- [ ] Ranking de municípios com **filtros por estado e região**
- [ ] Indicadores de cada município (população, PIB, PIB per capita)
- [ ] Contexto macro (Selic, câmbio, IPCA ao longo do tempo)
- [ ] **Explicação simples de como o ranking foi calculado**
- [ ] Deploy gratuito no **Streamlit Cloud** com **link público**
> 💡 "Pense no diretor de expansão do seu cliente abrindo esse link. Em **30 segundos** ele precisa entender quais cidades priorizar e por quê."

### Etapa 8 — GitHub e README
- [ ] **Commits frequentes e descritivos** (não vale um único "projeto final")
- [ ] `.gitignore` correto e `.env.example` (**nunca subir chaves**)
- [ ] `requirements.txt`
- [ ] README com: **o problema, o cliente, a arquitetura, prints do Streamlit, link do app publicado, como rodar, e seção "Como eu usei IA neste projeto"**

---

## 6. Entregáveis (checklist final)

- [ ] **Repositório GitHub** com código, `prd.md`, `spec.md`, `agents.md`, pasta `prompts/` e README completo
- [ ] **Banco no Supabase** (ou similar) com **bronze, silver e gold populadas**
- [ ] **Workflow n8n exportado (`.json`)** salvo no repositório **+ print de uma execução bem-sucedida**
- [ ] **Dashboard Streamlit publicado** com link público no README
- [ ] **Apresentação executiva (até 6 slides)** estilo pitch:
  1. O cliente e o problema dele
  2. Como o Radar de Expansão resolve
  3. A arquitetura (bronze → silver → gold)
  4. O ranking final e o que ele recomenda
  5. Como a IA foi usada na construção
  6. Próximos passos

---

## 7. Avaliação — 6 dimensões (e como vamos provar cada uma)

| Dimensão | Pergunta do avaliador | Evidência que vamos entregar |
|---|---|---|
| **Planejamento** | `prd.md`, `spec.md` e `agents.md` são claros e **específicos do projeto**? | Docs com números, códigos de API, regras e decisões do tema Farmácia; histórico de commits mostra docs antes do código |
| **Arquitetura** | 3 camadas coerentes? **Dá para rastrear o dado da gold até a bronze?** | Coluna `bronze_id` nas fatos da silver + query de rastreabilidade documentada no `spec.md` e no README |
| **Funcionamento** | Pipeline roda do início ao fim sem quebrar, com as duas APIs? | `backfill` e `incremental` idempotentes; log em `bronze.log_execucao` |
| **Automação** | n8n atualiza sozinho? | Workflow agendado + JSON exportado + print de execução com sucesso |
| **Entrega de valor** | Ranking responde à pergunta do cliente? Streamlit claro e utilizável? | Top 5 com justificativa por critério; página "Como calculamos"; teste dos 30 segundos |
| **Uso de IA** | `prompts/` e README mostram processo **real** com IA? | Prompts numerados por etapa com "o que ajustamos"; `CLAUDE.md`/`agents.md`; seção no README |

---

## 8. ⚠️ Erros comuns (o enunciado lista explicitamente) — nosso antídoto

| Erro comum | Antídoto no nosso projeto |
|---|---|
| Começar pelo código | Primeiro commit = `prd.md`, `spec.md`, `agents.md` |
| Docs genéricos ("se serve para qualquer projeto, não serve para o seu") | Critérios, pesos, faixas, agregados e decisões específicos de farmácia |
| Pedir tudo ao IBGE numa chamada só | Lote por período (e por UF quando necessário) — validado: todos os anos × todos os municípios retorna **HTTP 500** |
| Transformar o dado na ingestão | Bronze = payload íntegro em `jsonb`; transformação só na silver |
| Gold sem propósito | Cada tabela gold mapeada a perguntas do PRD (matriz no `spec.md`) |
| Ranking sem justificativa | Tabela `gold.metodologia_ranking` + página "Como calculamos" + justificativa de cada peso |
| Copiar e colar da IA sem revisar | Campo "o que ajustamos" em cada prompt registrado; revisão em PR |
| Deixar o n8n para a última semana | ⚠️ **Já estamos na última semana** → n8n começa em paralelo no D2 (ver `docs/PLANO_EXECUCAO.md`) |
| Subir chave de acesso no GitHub | `.env` + `.gitignore` + `.env.example` + `.claude/settings.json` bloqueando leitura do `.env` |

---

## 9. Materiais de apoio (links do enunciado)

- API do IBGE (geral): https://servicodados.ibge.gov.br/api/docs
- Localidades: https://servicodados.ibge.gov.br/api/docs/localidades
- Agregados v3: https://servicodados.ibge.gov.br/api/docs/agregados?versao=3
- SIDRA (achar tabelas/variáveis): https://sidra.ibge.gov.br
- Dados abertos BCB: https://dadosabertos.bcb.gov.br
- Exemplo BCB (Selic 2023): https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=01/01/2023&dataFinal=31/12/2023
- Supabase: https://supabase.com · Alternativas: https://neon.tech | https://railway.app
- Streamlit Cloud: https://streamlit.io/cloud
- Datacast (áudio): https://drive.google.com/drive/folders/1Y4DkhM6jogKHOl1GLMFlKtQlohWoUsmC

---

## 10. Recado final (espírito da avaliação)

- Projeto 1 = puxar dado de uma API e guardar num banco. Projeto 2 = **planejar como time profissional, construir com IA como parceira, organizar em camadas, cruzar duas fontes oficiais e entregar resposta clara a uma pergunta real**.
- O que o recrutador procura no GitHub: **sabe construir pipeline**, **sabe trabalhar com IA de forma organizada**, **sabe transformar dado em decisão**.
- "Encare como se a cliente existisse de verdade e o diretor de expansão estivesse esperando o seu link na sexta-feira."

---


## 11. O que o Datacast acrescenta (áudio de apoio, 19 min 48 s)

O áudio é uma conversa sobre o **lado de negócio** do Radar ("não é falar de sintaxe de código, de API ou de como criar pipeline"). **Não traz regra nova de entrega**, mas mostra **como o avaliador espera que o ranking seja pensado**.

- Transcrição revisada (TurboScribe conferida com Whisper): `docs/negocio/datacast_transcricao.md`.
- Citações literais conferidas, com o bloco de tempo: `docs/negocio/datacast_citacoes.md` (códigos **C1–C26**). **Só cite entre aspas o que estiver lá**, e ouça o trecho antes do pitch.
- Princípios de negócio derivados (PN-01 a PN-14): `docs/negocio/principios_negocio.md`.

> Os tempos abaixo são os **blocos do Whisper** (intervalos de ~25 s) em que a ideia aparece.

### 11.1 Ideias centrais (com o minuto no áudio)
| # | Ideia | Bloco | Citação | Impacto no nosso projeto |
|---|---|---|---|---|
| 1 | História de abertura: rede investe R$ 5 mi numa loja-conceito numa cidade do interior "bombando"; 10 meses depois o caixa sangra porque **o modelo viu crescimento populacional, mas ninguém cruzou com renda disponível** | 00:00–01:08 | C1, C2 | Ranking cruza crescimento com poder de compra; **alerta + penalidade de diluição** (PRD §5.3) |
| 2 | Errar o ponto custa caro: aluguel de 10 anos com multa alta, demissão, obra, **estoque parado perdendo validade**; uma loja ruim consome o lucro líquido de 3 a 5 lojas boas | 02:17–03:34 | C5 | Slide 1 do pitch; PRD §2 |
| 3 | Ver guindaste é **indicador atrasado**; geomarketing põe o método no lugar da sorte | 01:51–03:59 | C4, C6 | Narrativa do problema |
| 4 | **"Fator onde"** = 4 pilares do IBGE: população total, crescimento populacional, PIB do município e PIB per capita. Lidos isolados, "contam mentiras" | 03:59–06:31 | — | PRD §3 (onde × quando); PN-01 |
| 5 | Volume sem crescimento é **métrica de vaidade**: mercado parado = soma zero, guerra de preço. Cidade média crescendo = demanda nova, "oceano azul", famílias sem lealdade a marca | 04:23–05:39 | C7, C8 | Crescimento com o maior peso (30%); capitais fora; PN-03 |
| 6 | **Diluição**: se a população cresce 5% a.a. e o PIB 1% a.a., a cidade empobrece por habitante. PIB total = tamanho do bolo; PIB per capita = tamanho da fatia | 05:39–06:57 | C9, C10 | Crescimento real do PIB × crescimento da população (D-12) e penalidade (D-15) |
| 7 | **Não existe gabarito universal**: academia premium precisa de PIB per capita alto; **farmácia popular** vende produto de necessidade, inelástico, margem espremida → o que importa é o volume de cupons e a **densidade**, mesmo com PIB per capita mais baixo | 06:31–08:13 | C11, C12 | Critério **densidade** 15% (D-11); posicionamento **proximidade** (PRD §1.1) |
| 8 | "O algoritmo tem que ser calibrado de forma específica para cada cliente." "O dado cru não tem lado." | 07:48–08:13 | C13, C14 | 3 perfis de peso + simulador (D-14) |
| 9 | **"Fator quando"**: o onde não serve sem o quando; o diretor pergunta se "a situação do país suporta que a gente abra agora" | 08:13–09:28 | C15, C16 | Semáforo (P13) |
| 10 | **Selic**: expansão é alavancada (ou tem custo de oportunidade); com juros altos o **payback** de ~36 meses vai para 60–70 e a loja rende menos que título público | 09:28–10:21 | C17 | Texto do sinal juros: nível + custo de oportunidade |
| 11 | **IPCA** esmaga dos dois lados: corrói a renda do cliente e infla custos (dissídio, aluguel por IGP-M/IPCA, energia). Farmácia é mais resiliente (repassa preço) | 10:21–11:40 | C18 | Sinal **margem farma**: como o preço do remédio é regulado (CMED, reajuste anual), o IPCA farma × IPCA geral mostra se o custo sobe mais que o preço (D-13) |
| 12 | **Câmbio** escondido na operação: "até a farmácia popular sofre", porque os insumos farmacêuticos ativos (o áudio diz "APIs", *Active Pharmaceutical Ingredients*) são negociados em dólar | 11:14–12:58 | C19 | Sinal câmbio |
| 13 | É comum o modelo recomendar contenção: "Não abram absolutamente nenhuma loja este ano. Deixem o dinheiro no caixa." Deixar o concorrente se endividar no ciclo ruim pode ser a melhor jogada | 12:32–14:17 | C20 | Leitura **Cautela** diz "segurar o caixa" (PN-08) |
| 14 | O valor do engenheiro de dados é **sanear** dados públicos caóticos (portais instáveis, PDFs, formatos que mudam, **periodicidades assimétricas**: censo decenal, PIB com 2 anos de atraso, IPCA mensal, dólar diário). "O cliente não paga pelo dado. Ele paga pela eliminação do ruído. No fim do dia, ele paga pela confiança." | 14:17–16:44 | C21, C22 | Slide 3; checagens Q1–Q16 e rastreabilidade (PN-11) |
| 15 | Propósito: "motor de sobrevivência comercial, cruzando demografia lenta com macroeconomia rápida", para dizer **quais cidades focar agora** e se o momento pede **acelerar ou puxar o freio de mão**; dar a ferramenta, não só a resposta (paráfrase) | 17:11–17:37 | C23, C24 | P1 + P13 + simulador (PN-13) |

### 11.2 As 3 provocações ("testes de estresse para o modelo de vocês", 17:37–18:49) e a nossa resposta
| Provocação (literal) | Nossa resposta no projeto |
|---|---|
| **1.** "Muita gente numa cidade com renda muito baixa. É uma oportunidade de ouro no volume ou é uma armadilha?" (o próprio áudio: "depende da margem e da elasticidade do produto") | Para a Vitalis, **farmácia de proximidade**, é **oportunidade** quando há densidade e a economia acompanha: densidade pesa 15% e renda 20%. A **armadilha** é a cidade que cresce em gente e não em economia: ela recebe ⚠️ e **perde 10% da nota**. O perfil **Premium** do simulador mostra como o ranking mudaria para outro tipo de farmácia |
| **2.** "Vale mais a pena gastar uma fortuna para brigar por espaço numa capital que já está entupida de concorrente? Ou ir para uma cidade média que está crescendo quieta e dominar o mercado sozinho lá?" | **Cidade média.** Capitais fora da elegibilidade (o cliente quer sair da capital; mercado saturado = soma zero) e **crescimento com o maior peso** (30%) |
| **3.** "Como explicar o seu ranking super complexo, cheio de atrito econômico, para um diretor que não entende de dados e adora seguir só a própria intuição?" | Narrativa no pitch (história da loja que quebrou → Top 5 → semáforo), frase **"por quê"** em linguagem de dinheiro para cada cidade do Top 5, página "Como calculamos", **simulador** para o diretor testar a própria intuição e **teste dos 30 segundos**. "A narrativa conta tanto quanto o algoritmo" (C25) |

### 11.3 Reflexão final do áudio (para o slide 5 ou 6)
O próprio áudio avisa que é um desdobramento "que não está nem no texto original": a IA já cruza Selic, PIB e IPCA em segundos e tende a ser **conservadora** com o risco; o diferencial futuro pode ser a **coragem humana de assumir o risco** quando o modelo manda esperar. Uso no pitch: o Radar **informa** a decisão; quem decide é o diretor (PN-14). Frase literal possível: "O método salva o negócio dos tombos óbvios hoje." (C26)

### 11.4 Decisões do squad a partir do Datacast (13/12/2026)
| Ponto | Decisão | Onde está |
|---|---|---|
| Posicionamento da Vitalis | Proximidade (farmácia popular) | PRD §1.1 |
| Densidade | Entra com 15% (30/20/20/15/15) | PRD §5.2, D-11 |
| Alerta de diluição | Aparece na tela **e** reduz a nota em 10% | PRD §5.3, D-15 |
| Como usar o Datacast com IA | Base `docs/negocio/` + subagente `analista-negocio-farma` + `/checar-aderencia` | `docs/negocio/README.md` |
