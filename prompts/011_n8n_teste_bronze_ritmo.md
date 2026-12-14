# 011 — Etapa 6: n8n grava na bronze e ritmo do semáforo (T11, parte 1)

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 6 — n8n (e ajuste na 5 — Gold) |
| **Ferramenta** | Claude Code (extensão do VS Code), com o MCP do n8n |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `9157251` `1e583da` `6e4f390` `530592d` `d8c11aa` `6c6e8c8` |

## Prompt
```text
Retomada: leia CLAUDE.md, docs/TAREFAS.md e o último prompt em prompts/. Estamos na
T11 parte 1 (n8n no Docker, banco dev). Pendências da sessão anterior:
1) Ajuste o proteger.py para permitir UPDATE só em bronze.log_execucao (continua
   bloqueando UPDATE/DELETE em bronze.api_respostas), com teste.
2) Ritmo na gold: coluna nova, Favorável só após 2 meses seguidos.
3) O MCP do n8n está conectado (n8n-mcp). A credencial "Supabase Radar" eu crio na mão.
   Depois dela, use o MCP para importar n8n/teste_gravacao_bronze.json, executar duas
   vezes e conferir 1ª = linhas novas, 2ª = 0.
Mostre o plano curto antes.
```

### Prompts de ajuste
O "ok" do plano:
```text
Sim, siga os passos 1 a 4 no dev e inclua o MCP do n8n no hook
(bloquear SQL destrutivo na bronze também por ele). Push ao terminar.
```
Depois de criar a credencial, com a resposta às duas perguntas de negócio da IA:
```text
Credencial "Supabase Radar" criada e testada (SSL com Ignore SSL Issues no dev;
anote no n8n/README que no oficial usaremos o CA do Supabase).
Sim para as duas: 2 lojas no Neutro e "no máximo 1" na Cautela contam no total do
plano 2027. Atualize o PRD §5.6. Ligue os nós, rode duas vezes, confira e exporte.
Depois /registrar-prompt e push.
```

## O que a IA entregou
- **Hook** (`proteger.py`, `settings.json`, `tests/test_hooks.py`): na bronze, só o log aceita `update`. A regra vale também para o que a IA envia ao n8n.
- **Gold** (`V008`, `R12`, `R30`, `validacoes.py`, `tests/test_gold.py`): coluna `leitura_mes_anterior`. Favorável só libera 5 lojas no 2º mês seguido, e o número é o total do plano.
- **n8n** (`n8n/teste_gravacao_bronze.json`, `n8n/README.md`): workflow de 9 nós, criado pelo MCP, que abre o lote, chama o IBGE, confere a resposta, grava e fecha o lote.
- **Documentos:** PRD v1.7, spec v1.7 (D-22 e D-23), README, pitch, design e ambientes.

| Prova no dev | Resultado |
|---|---|
| Workflow, 1ª execução | 1 linha nova (98 → 99 na bronze) |
| Workflow, 2ª execução | 0 linhas novas, lote `sucesso` |
| Caminho do dado | os 4 valores de IPCA de nov/2026 na silver apontam para a linha gravada pelo n8n |
| jul/2026, 1º mês Favorável | 2 lojas |
| ago/2026, 2º mês seguido | 5 lojas |
| `python -m src.transformacao.validacoes` | 16 checagens, 0 falhas |
| `pytest` e `ruff` | passaram |

Os meses antigos foram testados em transações desfeitas.

## O que precisamos ajustar
- **O arquivo do pedido não existia.** `n8n/teste_gravacao_bronze.json` não estava na pasta nem no Git, e o MCP não importa JSON. A IA criou o workflow pelo MCP e exportou o arquivo.
- **O teste daria 0 já na 1ª vez** se repetisse uma chamada do backfill. Foi trocada por uma que faltava: só o IPCA de nov/2026.
- **Furos no hook, achados pelo `revisor-dados-sql`:** passavam o `insert` que altera a resposta já guardada, o `alter table` que apaga coluna e o n8n Cloud com outro nome de servidor. Corrigidos com teste.
- **Furo na Q17, também do revisor:** ela aprovava um semáforo de mês antigo. Agora confere o mês.
- **Texto que custaria dinheiro, achado pelo `analista-negocio-farma`:** "abrir agora 2 lojas", lido todo mês, viraria 4. O squad decidiu que o número é o total do plano.
- **Erro da IA:** pôs o ano 2027 fixo num comentário da função da gold. O `pytest` pegou.
- **Pendente:** no dev, o n8n não confere o certificado do banco. No oficial, usar o CA do Supabase.
- Outras correções ou rejeições do squad: `<preencher pelo squad>`

## Aprendizado
- Antes de provar "1ª = linhas novas", conferir se o banco já não tem aquele dado.
- Número de recomendação precisa dizer se é "a mais" ou "no total".
- `<preencher pelo squad>`
