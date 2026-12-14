# PRD — Radar de Expansão · Rede de Farmácias

| | |
|---|---|
| **Produto** | Radar de Expansão (Bússola Pública) |
| **Cliente** | **Vitalis Farma** (cliente fictício) — rede de farmácias de proximidade |
| **Vertical** | Varejo farmacêutico (medicamentos, genéricos, higiene e beleza) |
| **Versão** | v1.7 — 13/12/2026 (v1.6 + o ritmo conta o total do plano 2027) |
| **Responsáveis** | Squad `<nome do squad>` — `<nomes>` |
| **Status** | Critérios, pesos e diluição **decididos** (13/12). Itens ainda marcados com **[DECIDIR]** precisam de confirmação antes do código |

> Documento escrito com apoio de IA (ver `prompts/001` e `prompts/002`) e **revisado pelo squad**. Qualquer mudança de critério, peso ou escopo **atualiza este arquivo primeiro**.
> O raciocínio de negócio por trás das escolhas (Datacast do desafio) está em `docs/negocio/` — princípios **PN-01 a PN-14** em `docs/negocio/principios_negocio.md`.

### Histórico de versões
| Versão | O que mudou |
|---|---|
| v1.0 | 4 critérios (30/25/25/20), semáforo com 3 sinais |
| v1.1 | Datacast: densidade, alerta de diluição, 4º sinal (margem farma), perfis de peso e simulador |
| **v1.2** | Squad decidiu: posicionamento **proximidade**; densidade **15%**; diluição **alerta + desconto de 10% na nota** (§5.3); citações do Datacast conferidas |
| **v1.3** | Revisão de negócio do ranking (T08): **Poder de compra** passa a usar a **renda das famílias** (Censo 2022) no lugar do PIB per capita (§5.2); aviso **"PIB atípico"** (§5.3.1); municípios da **Região Metropolitana de São Paulo** fora do ranking (§5.1). Pesos e penalidade não mudaram |
| **v1.4** | **Top 5 recomendado** com no máximo 1 cidade por **região imediata** do IBGE (§5.7). Notas e posições do ranking não mudam. Na página "A história do Radar", o ranking ingênuo usa crescimento e PIB per capita (§5.8) |
| **v1.5** | **Ritmo de abertura**: quantas lojas abrir agora em cada leitura do semáforo (§5.6): Favorável 5, Neutro 2, Cautela no máximo 1 |
| **v1.6** | **Quando o ritmo muda** (§5.6): Cautela vale na hora; Favorável só libera as 5 lojas no 2º mês seguido |
| **v1.7** | **O ritmo é o total do plano 2027**, contando as lojas já abertas, nas três leituras (§5.6) |

---

## 1. Quem é o cliente

A **Vitalis Farma** é uma rede regional com lojas concentradas na **capital paulista e na Região Metropolitana de São Paulo** **[DECIDIR: número de lojas e história, se quiserem dar mais cor]**. O plano de 2027 é **sair da capital**: abrir **5 lojas novas** em **cidades médias**, começando por onde o retorno é mais provável.

### 1.1 Posicionamento (define os pesos do ranking) — ✅ decidido em 13/12: **proximidade**
A Vitalis é uma **farmácia de proximidade**: vende principalmente **medicamentos de uso contínuo e genéricos**, com um mix de **higiene e beleza**. Ticket médio moderado, margem apertada, receita puxada por **volume e recorrência** (muitos cupons por dia).

É o modelo que o Datacast chama de **"farmácia popular"** (produto de necessidade, demanda pouco elástica, margem espremida, receita por volume de cupons fiscais). Não confundir com o programa do governo Farmácia Popular.

Por isso, para ela, **volume e crescimento pesam mais que renda alta**. Uma rede de farmácias *premium* (dermocosméticos, manipulação) teria outros pesos — o app mostra esse perfil para comparação (§5.5).

### 1.2 Quem vai usar o Radar
- **Diretor de expansão** (usuário principal): precisa, em 30 segundos, saber **quais cidades priorizar e por quê**.
- **Diretoria financeira**: precisa saber **se o momento econômico favorece expandir agora** ou se é melhor segurar o caixa.

## 2. Problema atual

1. A escolha de praça é feita **no feeling** ("a cidade parece estar crescendo", "vi muito guindaste e prédio subindo", "o concorrente abriu lá"). Guindaste é indicador atrasado: quando aparece, a oportunidade de entrar barato já passou.
2. Errar custa caro: aluguel de longo prazo com multa de saída, obra, equipe e **estoque parado perdendo validade**. Uma loja ruim consome o lucro líquido de 3 a 5 lojas boas (Datacast, 02:17–03:08).
3. Olhar um indicador isolado engana: **cidade que cresce em habitantes, mas não em economia, empobrece por habitante**.
4. Os dados oficiais existem (IBGE e Banco Central), mas estão **espalhados, em formatos e periodicidades diferentes, sem histórico organizado**, e nada se atualiza sozinho.

## 3. Fator **onde** × fator **quando**

O Radar responde duas perguntas diferentes, com dados diferentes. Nas palavras do Datacast: "o fator onde não serve para quase nada sem o fator quando" (08:39–09:03).

| | **Fator onde** (qual cidade) | **Fator quando** (é hora?) |
|---|---|---|
| Natureza | Demografia e economia local — muda devagar | Macroeconomia nacional — muda rápido |
| Dados | IBGE: população, crescimento, densidade, idade, renda das famílias e PIB | BCB: Selic, dólar · IBGE: IPCA geral e de produtos farmacêuticos |
| Saída | **Ranking de municípios** | **Semáforo de momento** |
| Diferencia cidades? | Sim | Não (igual para todas) → **não entra na nota da cidade** |

### 3.1 Por que esses dados servem para farmácia (premissas de negócio)
| Premissa | Por que importa para a Vitalis | Dado |
|---|---|---|
| Demanda acompanha o número de moradores | Mais gente = mais receitas e compras de rotina | População estimada (IBGE 6579) |
| **Cidade que cresce** traz demanda nova, sem lealdade a marca; cidade parada vira guerra de preço | É onde uma rede nova entra sem roubar cliente | Crescimento Censo 2022 → estimativa mais recente |
| Farmácia de proximidade vive de **tração** (muitos cupons/dia): gente morando perto | Mais clientes no raio da loja | **Densidade demográfica** (população ÷ área, IBGE 4714) |
| **Idosos** concentram o uso contínuo de medicamentos | Frequência de compra e fidelidade | % 60+ (Censo 2022, IBGE 9514) |
| **Poder de compra** sustenta o ticket e o mix de higiene e beleza | Margem por loja | Renda mensal por pessoa da família (Censo 2022, IBGE 10295) |
| Crescimento sem economia junto = **diluição de renda** | Evita a "cidade bombando" que não paga a loja; **reduz a nota** (§5.3) | Crescimento real do PIB × crescimento da população |
| **Juros** encarecem obra e estoque e alongam o payback | Define se expandir agora | Meta Selic (BCB 432) |
| **Inflação** corrói a renda do cliente e infla custos (folha, aluguel, energia); o preço do remédio é regulado e reajustado uma vez por ano pela CMED | Pressão de margem | IPCA geral × IPCA Produtos farmacêuticos (IBGE 7060) |
| **Dólar**: insumos farmacêuticos ativos e itens importados | Pressão de custo | Câmbio dólar (BCB 10813) |

## 4. Perguntas de negócio

Cada pergunta aponta para a tabela gold que a responde (rastreio no `spec.md` §8).

| ID | Pergunta | Tabela gold | Tela do app |
|---|---|---|---|
| **P1** | **Se a Vitalis abrir 5 lojas em 2027, quais municípios são os melhores candidatos?** (Top 5 recomendado, §5.7, e posição por estado) | `ranking_expansao` | Ranking |
| P2 | Quais os 10 municípios elegíveis de maior potencial num estado ou região? (ex.: "Top 10 de SP") | `ranking_expansao` | Ranking (filtros) |
| P3 | Quais cidades médias **mais cresceram** em população entre o Censo 2022 e a estimativa mais recente? | `indicadores_municipio` | Ranking / Município |
| P4 | Quais cidades médias têm a **maior proporção de idosos (60+)**? | `indicadores_municipio` | Ranking / Município |
| P5 | Quais cidades médias têm **PIB per capita acima da média do próprio estado**? | `indicadores_municipio` | Município |
| P6 | Qual **região** concentra mais municípios no Top 50? | `ranking_expansao` | Ranking (resumo) |
| P7 | **Por que** um município ficou nessa posição? (nota de cada critério) | `ranking_expansao` + `metodologia_ranking` | Município / Como calculamos |
| P8 | Onde a **população cresce mais rápido que a economia** (economia por habitante encolhendo)? | `indicadores_municipio` | Ranking (alerta) / Município |
| P9 | O ranking muda se o cliente fosse uma farmácia **premium** (renda pesando mais)? | `ranking_expansao` (notas por critério) | Simulador de pesos |
| P10 | A **Selic** subiu ou caiu nos últimos 12 meses? Financiar a abertura ficou mais caro? | `contexto_macro` | Cenário econômico |
| P11 | A **inflação** (geral e de **produtos farmacêuticos**) está acelerando ou desacelerando? Os custos estão subindo mais rápido que o preço do remédio? | `contexto_macro` | Cenário econômico |
| P12 | O **dólar** subiu em 12 meses? | `contexto_macro` | Cenário econômico |
| **P13** | **O momento favorece expandir agora ou segurar o caixa?** | `momento_expansao` | Cenário econômico (semáforo) |

## 5. Ranking — quem entra, critérios, pesos e porquês

### 5.1 Quem é elegível (filtro antes da nota)
| Regra | Valor | Por quê |
|---|---|---|
| Faixa de população (estimativa mais recente) | **50 mil a 500 mil habitantes** **[DECIDIR]** | "Cidade média": sustenta uma loja de rede sem a saturação das metrópoles. Abaixo de 50 mil, uma usina ou mina sozinha distorce o crescimento do PIB, que decide o alerta de diluição |
| Capitais | **Excluídas** (27 códigos IBGE validados na API) | O cliente quer **sair da capital**; mercado saturado = disputa de soma zero |
| Região onde o cliente já atua — ✅ decidido em 13/12 | Os 39 municípios da **Região Metropolitana de São Paulo** ficam **excluídos** (lista do IBGE, API de localidades) | A Vitalis já tem lojas lá (§1). O plano de 2027 é **sair** dessa região, e uma loja nova perto das atuais poderia dividir o mesmo cliente |
| Dados completos | Os 5 critérios precisam existir | Sem dado, sem nota (ex.: município criado depois do Censo 2022). Falta de dado para o **alerta** de diluição não tira a cidade do ranking: ela só não recebe desconto e o app avisa "sem dado para o alerta" |

Municípios inelegíveis **continuam na tabela** com o primeiro motivo que valer, nesta ordem: `capital`, `regiao_atual_do_cliente`, `fora_da_faixa`, `dados_insuficientes`. A região do cliente fica em `gold.metodologia_ranking` (item `filtro_regiao_cliente`): para outro cliente, basta trocar o nome.

### 5.2 Critérios e pesos (perfil oficial: **Proximidade**) — ✅ decidido em 13/12
| Critério | Indicador | Peso | Direção | Justificativa |
|---|---|---|---|---|
| **Crescimento** | Crescimento anual composto da população, Censo 2022 → estimativa mais recente (% a.a.) | **30%** | maior = melhor | Demanda nova e mercado não saturado; é o sinal pedido para farmácia ("cidades médias que estão crescendo") |
| **Envelhecimento** | % da população com 60+ (Censo 2022) | **20%** | maior = melhor | Uso contínuo de medicamentos = recorrência e fidelidade |
| **Poder de compra** | Renda domiciliar mensal por pessoa, em média (R$, Censo 2022) | **20%** | maior = melhor | Ticket médio e mix de higiene e beleza; peso moderado porque a Vitalis é de proximidade, não premium |
| **Densidade** | Habitantes por km² (população atual ÷ área territorial) | **15%** | maior = melhor | Tração: mais gente perto da loja, mais cupons por dia |
| **Escala** | População estimada mais recente | **15%** | maior = melhor | Tamanho do mercado, dentro da faixa de cidades médias |
| **Total** | | **100%** | | |

**Por que renda das famílias, e não PIB per capita — ✅ decidido em 13/12 (T08).** O PIB mede o que a cidade produz, não o que o morador recebe. Petróleo, mineração, refinaria e centro de distribuição inflam o PIB sem passar pelo bolso de quem compra remédio. Exemplo: Maricá-RJ tem PIB de R$ 656 mil por pessoa ao ano (PIB de 2023), mas as famílias vivem com R$ 1.708 por pessoa ao mês, perto da média do Brasil, R$ 1.638 (Censo 2022). Com o PIB, ela era a 1ª do ranking. Outras saídas testadas:
- **Limitar o PIB per capita no percentil 90:** quase não muda nada (Maricá em 2º). É o **plano B**, com o mesmo aviso da §5.3.1, se a tabela do Censo sair do ar ou não couber no prazo.
- **PIB sem a indústria:** não resolve, porque parte do petróleo aparece como serviço, e o IBGE só publicou esse detalhe até 2021.
- **Excluir cidades com PIB per capita acima de 3 vezes a mediana do estado:** corte arbitrário, que tiraria 43 cidades por um indicador só (41 depois de excluir a Grande São Paulo) (PN-01).

O PIB continua no projeto: no alerta de diluição (§5.3), no aviso de PIB atípico (§5.3.1) e na pergunta P5.

### 5.3 Alerta e penalidade de diluição — ✅ decidido em 13/12: **aparece na tela e reduz a nota**
- **Crescimento real do PIB** = crescimento anual composto do PIB nos últimos 4 anos disponíveis (hoje 2019 → 2023), **descontada a inflação** (IPCA acumulado no período).
- **Alerta** quando a **população cresce mais rápido que o PIB real** → a economia por habitante está encolhendo: é o sinal que usamos para a diluição de renda. É a história que abre o Datacast: *"a cidade estava enchendo de gente, sim, mas de pessoas que simplesmente não tinham o poder de compra para sustentar o ticket médio daquela loja"* (00:47–01:08).
- **Penalidade:** cidade com alerta tem a **nota final multiplicada por 0,90** (desconto de 10%). Sem alerta, ou sem dado para calcular o alerta, a nota fica como está.
- **Por que penalizar, e não só avisar:** o critério de maior peso (crescimento, 30%) premia exatamente a cidade que cresce em gente. Sem desconto, o ranking repetiria o erro da história do Datacast e colocaria no topo a cidade que dilui renda.
- **Por que 10%, fixo:**
  1. É fácil de explicar ao diretor: "cidade com alerta perde 10% da nota".
  2. É grande o bastante para tirar do Top 5 uma cidade que só está lá pelo crescimento (no topo do ranking, as notas costumam estar a poucos pontos umas das outras).
  3. É pequeno o bastante para não eliminar uma cidade boa por ruído do indicador (janelas diferentes de população e PIB, PIB de cidades do agro que oscila com o preço das commodities).
  4. Multiplicar, e não subtrair pontos, mantém a escala 0–100 e afeta mais quem tem nota alta, que é onde a decisão acontece.
- **Calibração:** o valor (0,10) fica em `gold.metodologia_ranking` (item `penalidade_diluicao`), não no código. Na revisão do ranking (D4), o squad confere quantas cidades a penalidade troca no Top 10. Se trocar **mais de 3**, revisar o valor e registrar a decisão.
- **No app:** ⚠️ ao lado da cidade, frase "por quê" com os dois crescimentos (ex.: *"população +1,8% a.a., economia +0,6% a.a. real: a economia por habitante está encolhendo, nota −10%"*) e, no simulador, um botão para ver o ranking **com e sem** a penalidade.

#### 5.3.1 Aviso "PIB atípico" — ✅ decidido em 13/12: **aparece na tela e não muda a nota**
- **Quando aparece:** PIB per capita acima de **3 vezes a mediana** dos municípios do mesmo estado.
- **Por que existe:** o alerta de diluição compara população com PIB. Onde o PIB é puxado por petróleo, mineração ou porto, ele cresce sem que a renda das famílias cresça, e o alerta pode não acender. A ausência do ⚠️ de diluição nessas cidades **não é garantia**.
- **Por que não desconta nota:** é um aviso sobre a qualidade do dado, não um defeito da cidade.
- **No app:** ℹ️ ao lado da cidade, com a frase *"PIB atípico: o PIB por habitante passa de 3 vezes o da cidade típica do estado, o que pode vir de poucas atividades grandes. O alerta de diluição é pouco confiável aqui; confira antes de decidir."*
- O limite (3) fica em `gold.metodologia_ranking` (item `aviso_pib_atipico`).

### 5.4 Como a nota é calculada (explicação para o cliente)
1. Para cada critério, o município recebe uma nota de **0 a 100** conforme a **posição dele entre os elegíveis** (percentil): 100 = melhor do grupo.
   *Por que percentil?* Porque densidade, população e renda têm valores extremos, que distorceriam a comparação.
2. **Nota base = 30% Crescimento + 20% Envelhecimento + 20% Poder de compra + 15% Densidade + 15% Escala.**
3. **Nota final = nota base × 0,90 se houver alerta de diluição** (senão, nota final = nota base).
4. Desempate: maior população.
5. Ranking **nacional**; o app filtra por **região** e **estado** e mostra a posição nacional e no estado.

### 5.5 Robustez e simulador (o algoritmo calibrado por cliente)
| Perfil | Crescimento | Envelhecimento | Renda | Densidade | Escala | Uso |
|---|---|---|---|---|---|---|
| **Proximidade (oficial)** | 30 | 20 | 20 | 15 | 15 | Ranking recomendado |
| Pesos iguais | 20 | 20 | 20 | 20 | 20 | Teste de robustez |
| Premium (renda) | 20 | 15 | 40 | 10 | 15 | Responde P9 |

- A penalidade de diluição vale **nos três perfis** (o risco de diluição não depende do tipo de farmácia).
- **Teste de robustez**: se **7 ou mais** cidades do Top 10 oficial continuarem no Top 10 com pesos iguais, o ranking é **estável**; se não, explicamos a sensibilidade no app, dizendo quais cidades mudam e por quê. Os pesos **não** são ajustados para o teste passar. O mesmo teste é feito **sem a penalidade**, para mostrar o efeito dela.
  Resultado na v1.3 (13/12, banco dev): ficam **6 de 10**, entre elas as 5 primeiras. Itapema, Chapecó, Palhoça e Brusque saem porque dependem mais do crescimento. Pela regra, o ranking é **sensível aos pesos**, e o app diz isso. Sem a penalidade, ficam 8 de 10.
- **Simulador** no app: o diretor escolhe um perfil, ajusta os pesos, liga ou desliga a penalidade e vê o ranking mudar na hora. A ideia vem do Datacast: o Radar não dá só a resposta pronta, dá a ferramenta para a empresa achar o caminho dela (paráfrase de 17:11–17:37). Segue a frase do áudio "o algoritmo tem que ser calibrado de forma específica para cada cliente" (07:48–08:13).

### 5.6 Semáforo de momento (fator quando)
| Sinal | 🟢 Verde (+1) | 🟡 Amarelo (0) | 🔴 Vermelho (−1) |
|---|---|---|---|
| **Juros** | Selic caiu ≥ 1 p.p. em 12 meses | variação entre −1 e +1 p.p. | Selic subiu ≥ 1 p.p. |
| **Inflação** | IPCA 12m dentro do teto da meta (≤ 4,5%) | acima do teto, mas **desacelerando** (menor que 3 meses antes) | acima do teto e **acelerando** |
| **Câmbio** | Dólar médio do mês ≤ o de 12 meses antes | alta de até 10% | alta acima de 10% |
| **Margem farma** | IPCA farma 12m ≥ IPCA geral 12m (preço acompanha custo) | IPCA farma até 2 p.p. abaixo do geral | IPCA farma mais de 2 p.p. abaixo do geral (custo sobe mais que o preço) |

**Leitura geral** = soma dos pontos: **≥ +2 → Favorável** ("acelerar") · **≤ −2 → Cautela** ("segurar o caixa — a recomendação pode ser não abrir agora") · **demais → Neutro** ("abrir as melhores e reavaliar").

**Ritmo de abertura — ✅ decidido em 13/12:** a leitura diz **quantas** lojas ter agora; o Top 5 recomendado (§5.7) diz **quais**, na ordem.

| Leitura | Total de lojas do plano 2027 | O que dizemos ao diretor |
|---|---|---|
| 🟢 Favorável | **5** | Abrir as 5 do plano, contando as já abertas, começando pelas primeiras da lista |
| 🟡 Neutro | **2** | Ter 2 lojas no total, contando as já abertas: as 2 primeiras da lista. Reavaliar o semáforo no 2º semestre de 2027 |
| 🔴 Cautela | **no máximo 1** (ou nenhuma) | Segurar o caixa. Se já abriu alguma, não abrir outra agora; se não, só a 1ª da lista |

- **O número é o total do plano 2027 — ✅ decidido em 13/12:** conta as lojas já abertas, nas três leituras. Com 2 abertas e leitura Neutro, não se abre a 3ª. Com 1 ou mais abertas e leitura Cautela, não se abre outra. O Radar não sabe quantas já abriram: quem desconta é o diretor, e o texto diz isso.
- **Quando o ritmo muda — ✅ decidido em 13/12:** se a leitura mudar antes do 2º semestre, não é preciso esperar a reavaliação.
  - **Cautela vale na hora:** já no primeiro mês, segurar o caixa.
  - **Favorável só vale após 2 meses seguidos:** no primeiro mês, o ritmo continua o do Neutro (2 lojas). Se o mês seguinte confirmar, passa a 5. Se faltar dado do mês anterior, conta como não confirmado.
  - **Por quê:** uma loja aberta cedo demais custa caro para desfazer; esperar um mês para confirmar custa pouco.
- O semáforo é recalculado todo mês. A lista não muda por causa dele: macro não entra na nota (PN-07).
- Os números ficam em `gold.metodologia_ranking` (itens `recomendacao_lojas`, `ritmo_neutro` e `ritmo_cautela`), e o resultado em `gold.momento_expansao.lojas_recomendadas_agora`. Em Cautela, o número gravado é o máximo (1), e o texto diz que pode ser nenhuma.

A leitura **Cautela** é uma recomendação válida, não um erro do modelo. O Datacast defende isso ("Não abram absolutamente nenhuma loja este ano. Deixem o dinheiro no caixa.", 12:58–13:25): abrir com juros e custos altos enforca o balanço, e quem segura o caixa pode comprar ponto mais barato depois. O ranking continua valendo como **lista de prioridade** para quando o semáforo virar.

Limites **[DECIDIR]**. O teto de 4,5% corresponde à meta contínua de 3,0% com tolerância de 1,5 p.p. do CMN — **conferir se segue vigente** antes da entrega. O texto do app sempre mostra também o **nível** da Selic (cair para 13,75% ainda é juro alto) e lembra o custo de oportunidade: com juro alto, o payback da loja se alonga e um título público pode render mais.

### 5.7 Top 5 recomendado — ✅ decidido em 13/12: **no máximo 1 cidade por região imediata**
- **Regra:** descer o ranking nacional, da 1ª posição em diante, e ficar com a primeira cidade de cada **região imediata** do IBGE, até completar 5.
- **O que não muda:** nota, posição e Top 10. Não há limite por estado. A cidade que fica fora da recomendação continua no ranking, com a posição dela.
- **Por quê:** região imediata é o grupo de cidades em que as pessoas se deslocam para compras, trabalho e saúde. Duas lojas no mesmo grupo podem disputar o mesmo cliente. Nesta revisão, Balneário Camboriú, Itajaí e Itapema, todas no Top 10, são da mesma região imediata.
- **Por que não descontar na nota:** a nota mede o potencial da cidade. Ter uma vizinha melhor não torna a cidade pior.
- **No app:** os cartões mostram o Top 5 recomendado; a tabela mostra o ranking completo. Cidade pulada leva a explicação *"mesma região de Balneário Camboriú, que já está na recomendação"*.
- O número de lojas (5) e o limite por região (1) ficam em `gold.metodologia_ranking` (itens `recomendacao_lojas` e `recomendacao_por_regiao`).

### 5.8 Ranking ingênuo (contraexemplo da página "A história do Radar") — ✅ decidido em 13/12
Metade **nota de crescimento da população**, metade **nota de PIB per capita**, as duas de 0 a 100 pela posição entre as mesmas cidades elegíveis (§5.4), sem penalidade. É como se escolhe quando se olha só "a cidade está crescendo e tem dinheiro". Serve para mostrar o que muda quando entram renda das famílias, idosos, densidade, tamanho e o desconto por diluição; **não** recomenda cidade. Não temos dado de loja que prove o erro da outra lista, e a página não diz que prova. Planejado na T19.

## 6. Escopo

### Dentro
- Ingestão das APIs do **IBGE** (localidades, 6579, 5938, 7060, Censo 2022 4714, 9514 e 10295) e do **BCB** (432, 10813).
- Lakehouse **bronze → silver → gold** no Supabase (PostgreSQL).
- Ranking nacional com nota por critério, alerta e penalidade de diluição, aviso de PIB atípico, filtros por região e estado, simulador de pesos (3 perfis, com/sem penalidade).
- Contexto macro mensal desde **jan/2020** e semáforo de momento com 4 sinais.
- Atualização automática semanal com **n8n** (só busca o que é novo).
- Dashboard **Streamlit** público, com página "Como calculamos".
- Registro do uso de IA (`prompts/`, `agents.md`, `CLAUDE.md`, README) e base de conhecimento de negócio (`docs/negocio/`) com subagente de revisão.

### Fora (e por quê)
| Fora do escopo | Motivo | Próximo passo sugerido |
|---|---|---|
| Concorrência (nº de farmácias por cidade) | Não existe nas APIs do IBGE/BCB | CNPJ Receita (CNAE 4771-7/01), ANVISA/CNES |
| Ponto, aluguel, fluxo, bairro (geomarketing intramunicipal) | Dados intramunicipais, fora das fontes | Geodados de parceiros |
| Renda das famílias mais nova que 2022 | No IBGE, só o Censo mede a renda por município | Emprego formal e salários (RAIS, Caged) |
| Cobertura de plano de saúde | Fora das duas fontes obrigatórias | ANS dados abertos |
| Payback/ROI por loja | Sem dados de custo e venda da rede | Modelo financeiro com dados internos do cliente |
| Previsão de vendas / machine learning | Fora do prazo | Modelo de potencial de faturamento |
| Mapa geográfico | Exige malhas territoriais | API de malhas do IBGE |

## 7. Como saber que deu certo

**Negócio**
- [ ] O app mostra o **Top 5 recomendado** (§5.7) com a nota de cada critério, o alerta de diluição (e o desconto aplicado) e uma frase de "por quê" para cada cidade.
- [ ] **Teste dos 30 segundos**: alguém de fora do squad abre o link e diz quais 3 cidades priorizar e por quê.
- [ ] O semáforo responde "acelerar ou segurar o caixa" com os números que o sustentam e diz quantas lojas abrir agora (§5.6).
- [ ] Ranking **estável** no teste de robustez (§5.5) ou sensibilidade explicada; efeito da penalidade de diluição no Top 10 conhecido (§5.3).
- [ ] Revisão de negócio feita com o subagente `analista-negocio-farma` (sem violação dos princípios PN-01 a PN-14).
- [ ] Toda frase do Datacast entre aspas no pitch/README está em `docs/negocio/datacast_citacoes.md` e foi ouvida no áudio.

**Dados e engenharia**
- [ ] Bronze, silver e gold populadas; **≥ 99% dos municípios elegíveis com os 5 critérios**.
- [ ] Qualquer número da gold é **rastreável até o JSON original na bronze** (`spec.md` §9).
- [ ] Pipeline roda de ponta a ponta sem erro; **reexecutar não duplica dados**.
- [ ] n8n agendado executou com sucesso ao menos uma vez (print no README).
- [ ] Nenhuma chave no repositório.

**Processo com IA**
- [ ] Um prompt registrado por etapa, com "o que ajustamos".
- [ ] Commits frequentes, com docs antes do código no histórico.

## 8. Riscos e premissas
| Risco | Mitigação |
|---|---|
| Renda do Censo é de 2022 e é média: esconde desigualdade e não mostra mudança recente | Percentil (interessa a posição, não o valor), peso moderado (20%) e data do dado na tela |
| PIB puxado por petróleo, mineração ou porto esconde a diluição | Aviso "PIB atípico" (§5.3.1) |
| Topo do ranking concentrado num estado (na revisão de 13/12, Santa Catarina) | O Top 5 recomendado pega no máximo 1 cidade por região imediata (§5.7); filtro por estado no app. Não há limite por estado: o squad decidiu em 13/12 |
| Densidade municipal subestima cidades com grande área rural | Peso moderado (15%) e limitação explicada |
| Crescimento do PIB inclui variação de preço de commodities (cidades do agro) | Deflacionado pelo IPCA; penalidade moderada (10%) e calibrável; conferir no D4 se cidades do agro dominam os alertas |
| Penalidade de diluição tira do topo uma cidade boa por ruído do indicador | Desconto fixo e pequeno; teste com/sem penalidade; regra de revisão se trocar > 3 cidades do Top 10 |
| Transcrição automática do Datacast com erros | Citações conferidas nas duas transcrições (`docs/negocio/datacast_citacoes.md`) e ouvidas antes do pitch |
| PIB 2024 pode ser publicado durante o projeto | O incremental detecta o novo período e a gold recalcula sozinha (bom para demonstrar o n8n) |
| Estimativas anteriores a 2022 têm outra base | Crescimento populacional medido só a partir do Censo 2022 |
| Supabase gratuito pode pausar projetos inativos | Agendamento do n8n + acesso ao app; conferir a política atual no painel |
| Prazo curto (entrega 20/12/2026) | Plano diário em `docs/PLANO_EXECUCAO.md`; n8n em paralelo desde o D2 |

## 9. Glossário rápido
- **Cidade média**: 50 mil a 500 mil habitantes, não capital.
- **Renda das famílias**: renda mensal do domicílio dividida por quem mora nele, em média (Censo 2022).
- **Região imediata**: grupo de cidades próximas, definido pelo IBGE, em que as pessoas se deslocam para compras, trabalho e saúde. São 510 no país.
- **Top 5 recomendado**: as 5 primeiras do ranking com no máximo 1 cidade por região imediata.
- **PIB atípico**: PIB per capita acima de 3 vezes a mediana do estado; aviso de que o PIB diz pouco sobre o bolso do morador.
- **CAGR**: crescimento anual composto — quanto cresceu, em média, por ano.
- **Percentil**: posição relativa (0 = último, 100 = primeiro) entre os elegíveis.
- **Diluição**: população crescendo mais rápido que a economia; cada morador fica, em média, com menos renda. Gera alerta e desconto de 10% na nota.
- **Nota base / nota final**: soma ponderada das notas por critério / nota base depois da penalidade de diluição.
- **Fator onde / fator quando**: qual cidade / se é o momento.
- **Bronze / Silver / Gold**: dado bruto / dado tratado em modelo estrela / dado pronto para responder perguntas.
