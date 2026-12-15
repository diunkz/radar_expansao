# prd.md · Radar de Expansão (rede de farmácias)

## Problema
A **Bússola Pública**, consultoria de inteligência, atende uma **rede de farmácias** que quer abrir novas unidades. Hoje a diretoria de expansão escolhe as cidades no "achismo": percepção local, indicação de conhecidos e movimento do concorrente. Não há um critério único para comparar os 5.571 municípios do país.

Os dados para essa comparação são públicos (IBGE e Banco Central), mas chegam desorganizados, em formatos e periodicidades diferentes.

## Objetivo
O **Radar de Expansão**: um lakehouse (bronze → silver → gold) alimentado pelas APIs do IBGE e do Banco Central, atualizado sozinho pelo n8n, com um dashboard Streamlit que entrega um **ranking explicável de municípios médios em crescimento** e o contexto econômico do momento.

## Usuários
| quem | precisa de |
|---|---|
| Diretor de expansão | entender em 30 segundos quais cidades priorizar e por quê |
| Analista de negócio | filtrar por estado e região e comparar os indicadores |
| Time de dados | um pipeline rastreável, automatizado e reexecutável |

## Perguntas que o produto PRECISA responder
1. Se a rede abrir 5 unidades no próximo ano, quais são os 5 melhores municípios candidatos?
2. Quais são os 10 municípios de um estado (ex.: MG) ou de uma região com maior potencial para uma nova farmácia?
3. Quais cidades médias (50 a 500 mil habitantes) têm PIB per capita acima do PIB per capita do seu estado?
4. Quais municípios da faixa mais cresceram em população?
5. A Selic subiu ou caiu nos últimos 12 meses? Está mais caro financiar uma nova unidade?
6. A inflação (IPCA acumulado em 12 meses) está acelerando ou desacelerando?
7. O dólar subiu nos últimos 12 meses, encarecendo equipamentos e produtos importados?
8. O momento econômico favorece expandir agora ou esperar?

## Critérios do ranking

**Quem entra:** municípios com **50.000 a 500.000 habitantes** no ano mais recente de população (2026) e com os três critérios calculáveis. São 638 municípios na faixa, pelos dados consultados em 13/12/2026.

| critério | peso | por que entra |
|---|---:|---|
| Crescimento populacional (2024 → 2026) | 40% | a rede quer chegar antes em cidades que estão ganhando moradores |
| PIB per capita (PIB 2023 ÷ população 2024) | 30% | aproxima a atividade econômica local, que sustenta o consumo |
| População (2026) | 30% | tamanho potencial do mercado dentro da faixa |

Cada critério vira uma nota de 0 a 100 pelo **percentil** entre os municípios elegíveis.

`nota_final = 0,40 × nota_crescimento + 0,30 × nota_pib_per_capita + 0,30 × nota_populacao`

**Por que só cidades médias:** abaixo de 50 mil habitantes o mercado é pequeno para uma nova unidade da rede; acima de 500 mil estão as capitais e grandes centros, que dominariam o ranking pelo porte.

## Momento econômico
Selic, dólar e IPCA são nacionais: **não entram na nota**. O painel compara o último mês completo com o mesmo mês 12 meses antes e mostra um sinal para cada um:

| indicador | queda | alta |
|---|---|---|
| Meta da Selic | favorável | desfavorável |
| IPCA acumulado em 12 meses | favorável | desfavorável |
| Dólar (média mensal) | favorável | desfavorável |

Valor igual é "estável". Recomendação: **expandir agora** se 2 ou 3 sinais forem favoráveis; **esperar** nos demais casos.

## Escopo
- **Dentro:** localidades, população, PIB municipal, IPCA, meta da Selic e dólar; camadas bronze, silver e gold no Supabase; ranking; automação com n8n local; dashboard publicado no Streamlit Cloud; repositório no GitHub; apresentação executiva.
- **Fora:** endereço, bairro ou ponto comercial; concorrentes, aluguel, fluxo de pedestres, logística; dados internos da rede; previsão de vendas ou retorno financeiro.

## Limitações (devem aparecer no dashboard)
- O ranking é uma **triagem de municípios**, não uma decisão de investimento nem a indicação de um ponto.
- PIB per capita **não é** renda das famílias nem poder de compra.
- O PIB municipal (2023) é mais antigo que a população (2026). Como não há estimativa de população para 2023, o PIB per capita usa a de 2024.
- A janela de crescimento é curta (2024 → 2026), para não misturar estimativas anteriores e posteriores ao Censo 2022.

## Como saber que o projeto deu certo
- As 8 perguntas acima são respondidas pelo dashboard.
- O pipeline roda do início ao fim, com as duas APIs, sem quebrar e sem duplicar dados na reexecução.
- Todo número da gold pode ser rastreado até a bronze.
- O n8n atualiza os dados sozinho, com print de execução bem-sucedida.
- O dashboard tem link público e mostra critérios, pesos, anos de referência e limitações.
- A pasta `prompts/` e o README mostram o processo real de construção com IA.
- Os entregáveis estão completos: repositório, banco com as três camadas, workflow exportado, app publicado e apresentação de até 6 slides.
