---
name: Princípios de negócio do Radar
description: Regras de raciocínio de negócio (com fonte) que toda decisão, tela e slide precisa respeitar
---
# Princípios de negócio do Radar de Expansão (Vitalis Farma)

> **Para que serve:** transformar o Datacast e o posicionamento do cliente em regras **verificáveis**. A IA (e o squad) usa esta lista para revisar ranking, frases do app e pitch.
> **Fonte de cada princípio:** bloco do Datacast (ver `datacast_citacoes.md`) e/ou seção do `prd.md`.
> **Hierarquia:** se algo aqui contradizer o `prd.md`, **o `prd.md` vence** e este arquivo é corrigido.

## 1. Princípios

| # | Princípio | Fonte | Como aparece no projeto | Como verificar |
|---|---|---|---|---|
| PN-01 | **Nenhum indicador sozinho decide.** Lidos isoladamente, "contam mentiras". | Datacast 04:23; C1 | Nota = soma ponderada de 5 critérios | Nenhuma frase "por quê" cita só 1 número |
| PN-02 | **Crescimento sem renda é armadilha.** Se a população cresce mais rápido que a economia, a cidade empobrece por habitante. | C1, C2, C9 | Alerta **e** penalidade de diluição (PRD §5.3, D-12, D-15) | Cidade com ⚠️ tem nota final 10% menor e o app diz por quê |
| PN-03 | **Volume sem crescimento é vaidade;** mercado parado é soma zero (guerra de preço). | C7, C8 | Escala pesa 15%; crescimento pesa 30%; capitais e região atual do cliente fora; Top 5 recomendado com 1 cidade por região imediata (PRD §5.7) | Top 5 não é dominado pelas maiores cidades da faixa |
| PN-04 | **O posicionamento define os pesos.** Não existe gabarito universal. A Vitalis é **farmácia de proximidade/popular**: genérico, uso contínuo, margem apertada, receita por volume de cupons. | C11, C12, C13; PRD §1.1 | Perfil oficial **Proximidade** 30/20/20/15/15 | Pesos e justificativas iguais em PRD, spec e `gold.metodologia_ranking` |
| PN-05 | **Farmácia vive de tráfego.** Muita gente perto da loja compensa renda menor. | C12 | Critério densidade (15%) | Densidade aparece na tela Município e no "por quê" quando é o forte da cidade |
| PN-06 | **Renda é a das famílias, não o PIB.** PIB per capita mede a "fatia do bolo" que a cidade produz; petróleo e mineração o inflam sem passar pelo bolso do morador. | C1, C10; PRD §5.2 | Poder de compra 20% = renda mensal por pessoa do Censo 2022 (percentil); aviso "PIB atípico" (PRD §5.3.1) | `nota_renda` não usa PIB; "Como calculamos" diz que a renda é média e de 2022 |
| PN-07 | **Onde ≠ quando.** Macro é igual para todas as cidades: não entra na nota, vira semáforo. | C15, C16; D-08 | Ranking × semáforo de 4 sinais | Nenhuma variável macro em `nota_final` |
| PN-08 | **"Segurar o caixa" é recomendação válida.** Com juros, inflação e dólar contra, o modelo pode dizer "não abra agora". | C17, C20 | Leitura **Cautela** com texto explícito | Simular Cautela: o texto diz "segurar o caixa" sem rodeio |
| PN-09 | **Inflação esmaga dos dois lados;** em farmácia o preço é regulado (CMED, reajuste anual), então custo pode subir mais que preço. | C18; `contexto_varejo_farma.md` | Sinal **margem farma** (IPCA farma × IPCA geral) | Sinal usa a categoria 7662 da tabela 7060 |
| PN-10 | **O dólar está escondido na operação.** Insumos farmacêuticos ativos (IFAs) são cotados em dólar. | C19 | Sinal câmbio | — |
| PN-11 | **O cliente paga pela confiança.** Número sem origem não vale. | C21, C22 | Rastreabilidade gold → bronze; checagens Q1–Q17 | Query do spec §9 roda para qualquer cidade do Top 5 |
| PN-12 | **Fale a língua do dinheiro e conte uma história.** Diretor decide por intuição; a narrativa conta tanto quanto o algoritmo. | C23, C25 | Frase "por quê", teste dos 30 s, pitch em narrativa | Alguém de fora entende o Top 3 em 30 s |
| PN-13 | **Dar a ferramenta, não só a resposta.** O diretor pode testar outros pesos. | 17:11–17:37 (paráfrase) | Simulador com 3 perfis + sliders + liga/desliga penalidade | Simulador mostra quantas cidades entram/saem do Top 10 |
| PN-14 | **O Radar informa; quem decide é o diretor.** A IA tende a ser conservadora com risco. | 18:49–19:41 (paráfrase) | Slide 5/6; texto do semáforo não "proíbe", recomenda | Nenhum texto do app diz "proibido" ou "garantido" |

## 2. Respostas do squad às 3 provocações (resumo)
1. **Muita gente com pouca renda: oportunidade ou armadilha?** Para farmácia de proximidade, **oportunidade**, se houver densidade e a economia não estiver diluindo. Densidade pesa 15% e renda só 20%; a armadilha é a cidade que **cresce em gente e não em economia**, e essa perde 10% da nota (PN-02). O perfil Premium mostra o outro lado.
2. **Capital saturada ou cidade média que cresce quieta?** Cidade média: capitais fora da elegibilidade e crescimento com o maior peso (PN-03).
3. **Como explicar a um diretor intuitivo?** História de abertura (a loja que quebrou), Top 5 com frase "por quê", semáforo em linguagem de dinheiro, simulador para ele testar a própria intuição (PN-12, PN-13).

## 3. Decisões tomadas pelo squad em 13/12/2026 (Diego)
| Pergunta [DECIDIR] | Decisão | Registro |
|---|---|---|
| Posicionamento da Vitalis | **Proximidade** (farmácia popular) | PRD §1.1 |
| Densidade entra com 15%? | **Sim**: 30/20/20/15/15 | PRD §5.2 |
| Alerta de diluição só na tela ou também na nota? | **Os dois**: alerta na tela + desconto de 10% na nota final | PRD §5.3, spec D-15 |
| Como medir o poder de compra? (T08) | **Renda das famílias** do Censo 2022 no lugar do PIB per capita, com aviso "PIB atípico". Plano B: PIB per capita limitado no percentil 90 | PRD §5.2 e §5.3.1, spec D-17 e D-18 |
| Cidades da Grande São Paulo entram? (T08) | **Não**: a Vitalis já atua lá (`regiao_atual_do_cliente`) | PRD §5.1, spec D-19 |
| Duas lojas em cidades vizinhas? (T08) | Sem limite na nota nem por estado; o **Top 5 recomendado** pega no máximo 1 cidade por região imediata do IBGE | PRD §5.7, spec D-20 |
| Quantas lojas abrir em cada leitura do semáforo? | Favorável **5**, só no 2º mês seguido (no 1º, **2**); Neutro **2** e reavaliar no 2º semestre; Cautela **no máximo 1**, ou nenhuma, já no 1º mês. O número é o **total** do plano 2027, com as já abertas | PRD §5.6, spec D-21 a D-23 |
| Com o que comparar na página "A história do Radar"? (T19) | Ranking ingênuo: metade crescimento, metade PIB per capita | PRD §5.8 |

## 4. Glossário de negócio
- **Farmácia de proximidade / popular:** loja de bairro, foco em genéricos e uso contínuo, preço baixo, muitos cupons por dia. "Popular" aqui é o modelo de loja, não o programa do governo "Farmácia Popular".
- **Ticket médio:** valor médio por compra (cupom).
- **Tração / tráfego:** número de clientes que passam e compram por dia.
- **Diluição:** população crescendo mais rápido que a economia; cada morador fica, em média, com menos renda.
- **Payback:** tempo para a loja devolver o investimento.
- **Custo de oportunidade:** o quanto o dinheiro renderia parado num título público (Selic).
- **Geomarketing:** inteligência de mercado cruzada com geografia.
- **Fator onde / fator quando:** qual cidade / se é a hora.
- **IFA:** insumo farmacêutico ativo (em inglês, API).
- **CMED:** câmara que regula o preço máximo de medicamentos no Brasil.
