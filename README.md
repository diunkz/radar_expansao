# 💊 Radar de Expansão — Rede de Farmácias

> **Onde a Vitalis Farma deve abrir as próximas 5 lojas — e se é hora de expandir.**
> Lakehouse (bronze → silver → gold) com dados oficiais do **IBGE** e do **Banco Central**, atualizado sozinho pelo **n8n** e entregue num **dashboard Streamlit**.
> Projeto Integrador 2 — Data Challenge Xperiun · Fase 2 (T01) · Consultoria fictícia **Bússola Pública**.

🔗 **App publicado:** `<link do Streamlit Cloud>`
🎞️ **Pitch (6 slides):** `docs/apresentacao.pdf`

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

Cada critério vira nota de 0 a 100 pela posição entre as cidades elegíveis; a nota base é a média ponderada. **Cidade onde a população cresce mais rápido que a economia (PIB real) recebe ⚠️ e perde 10% da nota** (diluição de renda). Onde o PIB por habitante é muito maior que o da cidade típica do estado (sinal de petróleo, mineração ou porto), o app mostra ℹ️ **PIB atípico**: o alerta é menos confiável ali. Selic, câmbio, IPCA e **margem farma** (IPCA de produtos farmacêuticos × IPCA geral) formam o semáforo "acelerar ou segurar o caixa". No app, um **simulador** compara o perfil oficial com pesos iguais e com uma farmácia premium.

O raciocínio de negócio (a partir do Datacast do desafio) está em [`docs/negocio/`](docs/negocio/).

## 4. Resultado
> `<preencher: Top 5 recomendado com uma frase de "por quê" para cada cidade + leitura do semáforo>`

## 5. Arquitetura
```
IBGE / BCB ──► Python (backfill) | n8n (incremental, semanal) ──► bronze (JSON íntegro)
          ──► silver (modelo estrela) ──► gold (ranking, indicadores, macro) ──► Streamlit
```
Diagrama completo, modelo de dados e regras: [`spec.md`](spec.md). Códigos e pegadinhas das APIs: [`docs/REFERENCIA_APIS.md`](docs/REFERENCIA_APIS.md).

![Arquitetura](docs/img/arquitetura.png)

## 6. Prints
| Ranking | Município | Cenário econômico | n8n (execução ok) |
|---|---|---|---|
| ![](docs/img/app_ranking.png) | ![](docs/img/app_municipio.png) | ![](docs/img/app_cenario.png) | ![](docs/img/n8n_execucao_ok.png) |

## 7. Como rodar
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # preencha DEV_ e/ou OFICIAL_; SUPABASE_ALVO=dev
python -m src.comum.testar_conexao                  # mostra o alvo e a versão do Postgres
python -m src.banco.migrar                          # migrations idempotentes (schemas, tabelas, views, funções)
python -m src.pipeline --modo backfill              # carga completa
python -m src.pipeline --modo incremental           # só o que é novo
python -m src.transformacao.validacoes              # checagens de qualidade
streamlit run src/app/app.py
```
Automação: importe `n8n/radar_expansao_semanal.json` no n8n, configure a credencial Postgres (pooler do Supabase) e ative o agendamento (segunda, 06:30).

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
