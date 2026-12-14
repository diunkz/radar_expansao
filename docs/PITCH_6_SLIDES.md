# Pitch executivo — até 6 slides (roteiro) · v1.5

> Formato exigido: estilo pitch, **até 6 slides**, nesta ordem de temas. ~1 minuto por slide.
> Público imaginário: **diretor de expansão da Vitalis Farma** + avaliadores técnicos.
> Regra: cada slide tem **1 mensagem** (o título é a mensagem) e **1 visual**.
> **Narrativa** (Datacast, provocação 3): história → números → recomendação. "A narrativa conta tanto quanto o algoritmo" (C25).
> **Citações:** entre aspas, só frases de `docs/negocio/datacast_citacoes.md` (códigos C1–C26), e **alguém ouve o bloco no áudio** antes do ensaio. O resto é paráfrase, sem aspas.
> **Números:** só da gold (ou da API, com data). Nada inventado.

---

## Slide 1 — O cliente e o problema
- **Título (mensagem):** "A Vitalis Farma vai abrir 5 lojas em 2027 — e hoje escolhe as cidades no feeling."
- **Abertura (história, 20 s):** uma rede aprova R$ 5 milhões para uma loja-conceito numa cidade do interior que "está bombando". Dez meses depois, o caixa sangra: o modelo viu a população crescer, mas "ninguém cruzou isso com a métrica de renda disponível" (C1). (Deixar claro que é o caso contado no Datacast do desafio.)
- **Conteúdo:** quem é a Vitalis (farmácia de proximidade na capital e na Grande São Paulo, quer sair da região); como decide hoje ("a cidade parece crescer", "vi guindaste", "o concorrente abriu lá"); custo de errar: aluguel de 10 anos, obra, equipe, estoque vencendo; uma loja ruim "consome o lucro líquido de 3, 4, às vezes 5 unidades" (C5).
- **Visual:** 3 frases de feeling riscadas → "os dados oficiais existem e são gratuitos".
- **Fala:** "O problema não é falta de dado, é falta de engenharia de dados e de método."

## Slide 2 — Como o Radar de Expansão resolve
- **Título:** "Um ranking de cidades feito para uma farmácia de proximidade + um semáforo que diz se é hora."
- **Conteúdo:**
  - **Fator onde** (ranking): Crescimento 30% · Idosos 20% · Poder de compra 20% (renda das famílias, não PIB) · **Densidade 15%** · Escala 15%. Por quê: farmácia de proximidade vive de volume de cupons e uso contínuo; "o algoritmo tem que ser calibrado de forma específica para cada cliente" (C13).
  - **Alerta de diluição**: cidade onde a população cresce mais rápido que a economia leva ⚠️ e **perde 10% da nota** (a história do slide 1 não se repete).
  - **Aviso de PIB atípico**: onde petróleo, mineração ou porto inflam o PIB, o app avisa (ℹ️) que o alerta é menos confiável. Não muda a nota.
  - Filtro: cidades de 50–500 mil hab., fora das capitais e da Grande São Paulo, onde a Vitalis já atua.
  - **Fator quando** (semáforo): Selic, dólar, inflação e **margem farma** (inflação do remédio × inflação geral). "O fator onde não serve para quase nada sem o fator quando" (C15).
- **Visual:** diagrama onde × quando, ou print de "Como calculamos".

## Slide 3 — A arquitetura (bronze → silver → gold)
- **Título:** "Do JSON do IBGE e do BCB até a decisão, com cada número rastreável."
- **Conteúdo:** IBGE (localidades, 6579, 5938, 7060, Censo 2022 4714, 9514 e 10295) + BCB (432, 10813) → bronze (JSON íntegro) → silver (modelo estrela) → gold (ranking, indicadores, macro, momento) → Streamlit; n8n toda segunda busca só o que é novo.
- **Mensagem de negócio:** "O cliente não paga pelo dado. Ele paga pela eliminação do ruído. No fim do dia, ele paga pela confiança." (C22)
- **Destaques técnicos (escolher 2):** limite do IBGE resolvido com lotes por período/UF; **periodicidades assimétricas** (censo, PIB 2 anos atrasado, IPCA mensal, dólar diário) alinhadas na gold; bronze idempotente com hash; rastreabilidade gold → bronze por `bronze_id`.
- **Visual:** diagrama de arquitetura + print do n8n verde.

## Slide 4 — O ranking final e o que ele recomenda
- **Título:** "Começar por <cidades para abrir agora>: o momento é <Favorável / Neutro / Cautela>." (Cidades: as primeiras `lojas_recomendadas_agora` da lista recomendada.)
- **Conteúdo:**
  - **Top 5 recomendado** (no máximo 1 cidade por região imediata, PRD §5.7) com nota final e a frase "por quê" (os 2 pontos fortes + ⚠️ se houver).
  - **Robustez:** "X de 10 cidades se mantêm no Top 10 com pesos iguais" (menos de 7: dizer que o ranking é sensível aos pesos e quais cidades mudam) e "a penalidade de diluição trocou Y cidades do Top 10".
  - **Semáforo** com os números (Selic e variação em 12 meses, IPCA 12m geral × farma, dólar em 12 meses) e a leitura.
  - **Recomendação** conforme a leitura (número de `momento_expansao.lojas_recomendadas_agora`, PRD §5.6):
    - Favorável (2 meses seguidos; no primeiro, vale o ritmo do Neutro) → "abrir as 5 do plano, contando as já abertas, começando pelas primeiras da lista";
    - Neutro → "ter 2 lojas no total, contando as já abertas: as 2 primeiras da lista recomendada; reavaliar o semáforo no 2º semestre de 2027";
    - Cautela → "**segurar o caixa**: no máximo 1 loja no total, contando as já abertas, ou nenhuma, e usar a lista como fila de prioridade quando o momento virar" (o Datacast defende essa leitura: C20).
- **Visual:** print da tela Ranking (tabela com barras e ⚠️) — números **reais** da gold.

## Slide 5 — Como a IA foi usada na construção
- **Título:** "IA como parceira, com regras escritas, revisão de negócio e revisão humana em cada etapa."
- **Conteúdo:** documentos antes do código (`prd.md`, `spec.md`, `agents.md`); `CLAUDE.md` + regras que impedem a IA de ler segredos e apagar a bronze; **base de negócio `docs/negocio/`** com o Datacast transcrito, conferido e virado em 14 princípios; **subagente `analista-negocio-farma`** que revisou o ranking e os textos; N prompts em `prompts/` com o que foi ajustado; 2 exemplos reais em que a IA errou e o squad corrigiu (ex.: transcrição automática com "percáptata" no lugar de *per capita*: por isso conferimos as citações).
- **Fecho (paráfrase do Datacast, 18:49–19:41):** a IA tende a ser conservadora com o risco; o Radar **informa**, quem decide é o diretor. Literal opcional: "O método salva o negócio dos tombos óbvios hoje." (C26)
- **Visual:** linha do tempo das etapas com o nº de prompts por etapa.

## Slide 6 — Próximos passos
- **Título:** "Próximo passo: medir a concorrência e o ponto em cada cidade."
- **Conteúdo:** concorrência (CNPJ da Receita – CNAE 4771-7/01, ANVISA/CNES); emprego formal e salários (RAIS, Caged) para atualizar a renda de 2022; cobertura de planos de saúde (ANS); geomarketing dentro da cidade (bairro, fluxo); payback por loja com dados internos; replicar o Radar para outros clientes da Bússola Pública trocando só o perfil de pesos (o simulador já faz isso).
- **Visual:** roadmap em 3 colunas (agora → 3 meses → 6 meses) + **link/QR do app**.

---

### Dicas
- Abrir o app ao vivo no slide 4 (se a avaliação permitir) e mexer no **simulador** (Proximidade → Premium) para responder a provocação 1 na hora.
- Ter na manga a query de rastreabilidade (spec §9) para mostrar uma cidade do Top 5 até o JSON original.
- Números com fonte e data de referência no rodapé ("IBGE, estimativa 2026; renda do Censo 2022; PIB 2023; BCB até dd/mm").
- Antes do ensaio: pedir ao subagente `analista-negocio-farma` para revisar o roteiro e marcar ☑ na coluna "Ouvido?" de `datacast_citacoes.md`.
