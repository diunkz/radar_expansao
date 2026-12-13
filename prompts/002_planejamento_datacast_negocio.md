# 002 — Etapa 1: Datacast no planejamento (PRD/spec v1.2) e base de negócio para a IA

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 1 – Planejamento com IA |
| **Ferramenta** | Claude (Projeto no claude.ai, thread de trabalho com acesso aos arquivos do kit) |
| **Quem conduziu** | Diego Lima |
| **Commits relacionados** | `<preencher após o commit>` |

## Contexto
O `Datacast.m4a` (19 min 48 s) foi transcrito duas vezes: Whisper *small* (com tempos, mais erros) e TurboScribe (mais limpa, sem tempos). Uma primeira rodada com IA gerou a **v1.1** do `prd.md`, do `spec.md` e do `DESAFIO_COMPLETO.md` §11 (densidade, alerta de diluição, 4º sinal do semáforo, perfis de peso), deixando 3 pontos **[DECIDIR]**. O prompt daquela rodada não foi guardado `<colar aqui se alguém tiver>`. Este registro cobre a rodada seguinte (v1.1 → v1.2).

## Prompt
```text
Após ler a transcrição do Datacast,
O áudio tem cerca de 20 minutos e não traz regra nova de entrega. Ele trata do lado de negócio: como o avaliador espera que o ranking seja pensado. Isso mudou cinco coisas no PRD e no spec:

1. Crescimento cruzado com renda. O áudio abre com uma rede que abre uma loja cara numa cidade que crescia em gente, mas não em renda, e quebra em 10 meses. Criei um alerta de diluição: ele marca as cidades onde a população cresce mais rápido que o PIB descontada a inflação.
2. Farmácia vive de movimento. O áudio diz que farmácia popular precisa de muita gente perto da loja, mesmo com renda menor. Entrou o critério densidade (habitantes por km², da tabela 4714 do Censo 2022, que testei na API agora). Os pesos ficaram: crescimento 30%, idosos 20%, renda 20%, densidade 15% e população 15%.
3. Ranking ajustado ao tipo de cliente. Defini a Vitalis como farmácia de proximidade. O app ganha um simulador com três conjuntos de pesos para comparar: o oficial, pesos iguais e "premium", em que a renda pesa mais.
4. Momento econômico. O semáforo ganhou um 4º sinal: a inflação de produtos farmacêuticos comparada à inflação geral. Como o preço do remédio é regulado, isso mostra se os custos sobem mais rápido que o preço. A leitura "Cautela" passa a dizer claramente que a recomendação pode ser segurar o caixa, como o áudio defende.
5. As 3 provocações do áudio estão respondidas no `DESAFIO_COMPLETO.md`, seção 11, com o minuto de cada ideia. São elas:
   * Muita gente com pouca renda é oportunidade ou armadilha?
   * Brigar pela capital ou dominar uma cidade média?
   * Como explicar o ranking a um diretor que decide por intuição?

Antes de programar, o squad precisa decidir três pontos novos, marcados com [DECIDIR]:

* se o posicionamento é mesmo "proximidade"

Diego: Entendo que sim para farmácia popular

* se a densidade entra com 15%;

Pode ser

* se o alerta de diluição só aparece na tela ou também baixa a nota.

acho que os dois

A transcrição em `DATACAST_TRANSCRICAO.md` é automática e tem erros de reconhecimento, como "percáptata" no lugar de per capita. Confiram o trecho original antes de citar algo no pitch.

Preciso que atualize de forma completa, com datacast, e avalie a melhor forma de trabalharmos com Datacast, talvez criar um agente especialista em intelligencia de negócios, ou bases de conhecimento de intelligencia de negócio, enfim, avalie as melhores praticas para iniciarmos o trabalho e atualize os arquivos do projeto.
```
Anexos: `prd.md` v1.1, `spec.md` v1.1, `DESAFIO_COMPLETO.md` v1.1, `DATACAST_TRANSCRICAO.md` (Whisper) e `Datacast (1).txt` (TurboScribe).

## O que a IA entregou
- **Transcrição revisada** (`docs/negocio/datacast_transcricao.md`, cópia em `2_conhecimento/DATACAST_TRANSCRICAO.md`): base TurboScribe conferida com Whisper, 17 seções com tempo aproximado, tabela de erros corrigidos e 2 trechos que nenhuma transcrição resolve ("atração"/"tração"; "sendo a resposta pronta").
- **Citações conferidas** (`docs/negocio/datacast_citacoes.md`): 26 frases literais (C1–C26) com o bloco de tempo, status da conferência e coluna "Ouvido?"; paráfrases que **não** podem ir entre aspas.
- **PRD v1.2**: 3 decisões registradas; §5.3 com **penalidade de diluição** (nota final × 0,90, justificativa, regra de calibração); nota base × nota final; Cautela explicada; citações corrigidas para o texto literal; novos critérios de sucesso e riscos.
- **Spec v1.2**: `nota_base`, `fator_penalidade`, `posicao_sem_penalidade` no `gold.ranking_expansao`; item `penalidade_diluicao` (tipo `ajuste`, coluna `fator`) e coluna `principio` em `gold.metodologia_ranking`; regras §6.2 e §6.3; checagens Q14 e Q15; simulador com chave com/sem penalidade; regra da frase "por quê"; decisão **D-15**.
- **Base de negócio** `docs/negocio/`: `principios_negocio.md` (PN-01 a PN-14, respostas às provocações, glossário), `contexto_varejo_farma.md`, `README.md` com a recomendação de como usar o Datacast com IA.
- **Claude Code**: subagente `.claude/agents/analista-negocio-farma.md` (só leitura); `/checar-aderencia` recriado com a parte de negócio; `/registrar-prompt`, `.claude/settings.json`, `.env.example`, `.gitignore` e `.streamlit/config.toml` recriados (não vieram no upload do kit).
- Atualizados para v1.2: `agents.md` (§10 novo), `CLAUDE.md`, `README.md`, `DESAFIO_COMPLETO.md` §11 (tempos e citações corrigidos, §11.4 decisões), `PLANO_EXECUCAO.md`, `PITCH_6_SLIDES.md`, `KICKOFF_PROMPTS.md` (Prompt 6b), `REFERENCIA_APIS.md` (tabela 4714), instruções e descrição do Projeto, `00_LEIA-ME_PRIMEIRO.md`.

## O que a IA corrigiu da v1.1
- Citações que estavam entre aspas mas não eram literais (ex.: "o algoritmo tem que ser calibrado para cada cliente" → literal: "...calibrado **de forma específica** para cada cliente"; "paga pela eliminação do ruído — pela confiança" → frase literal completa).
- "Tração" aparecia como se fosse fala do áudio: as duas transcrições ouviram "atração". Virou paráfrase.
- Alguns tempos do §11 ajustados aos blocos reais do Whisper (ex.: "não abram nenhuma loja" começa no bloco 12:32, não 12:58).
- Referências à tabela 4709 trocadas por 4714 no README, no KICKOFF e na REFERENCIA_APIS.

## O que precisamos ajustar
> `<preencher pelo squad>` — sugestões do que conferir:
> - O fator de 10% da penalidade faz sentido? Conferir no D4 com a Q15 (quantas cidades troca no Top 10).
> - A tabela 4714 não foi chamada nesta rodada (a rede da IA bloqueia o IBGE); vale o teste do Diego. Conferir variáveis 93, 6318 e 614 no notebook do D2.
> - Ouvir no áudio as citações que forem para o pitch.

## Aprendizado
- Duas transcrições automáticas erram em lugares diferentes: cruzar as duas pegou erros que cada uma sozinha esconderia ("vencendo de gente", "frio de mão").
- Separar **conhecimento de negócio** (arquivos versionados + subagente revisor) das **regras técnicas** (`agents.md`) evita encher o contexto do Claude Code com 20 minutos de áudio em toda tarefa de código.
