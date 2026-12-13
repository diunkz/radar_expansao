# 005 — Etapa 2: exploração das APIs do IBGE e do Banco Central

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 2 Exploração |
| **Ferramenta** | Claude Code (extensão do VS Code) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | nenhum ainda: a pasta não era um repositório Git nesta data `<preencher pelo squad>` |

## Prompt
O texto foi colado duas vezes na mesma mensagem; está abaixo como foi enviado.

```text
Leia CLAUDE.md, prd.md, spec.md (§3) e docs/REFERENCIA_APIS.md.
Etapa 2 do desafio: descoberta das APIs públicas. Antes de codar o pipeline,
crie notebooks/01_exploracao_apis.ipynb que, só com requests:
1. IBGE: liste os períodos de 6579, 5938, 7060 e 4714; mostre a estrutura do
   JSON de 1 chamada de cada uma (6579/9324, 5938/37, 4714 vars 93|6318|614,
   9514 de 1 UF, 7060 com classificação 315[7169,7662]); conte municípios
   e valores especiais ("-", "...", "X"); reproduza o HTTP 500 de all × N6[all].
2. BCB: SGS 432 e 10813 de 1 ano; mostre o erro sem data e com mais de 10 anos.
3. Ao final, uma tabela "confirmado × spec": o que bate e o que diverge.
Me mostre o plano antes de escrever. Não grave nada no banco.
Ao terminar, rode /registrar-prompt.Leia CLAUDE.md, prd.md, spec.md (§3) e docs/REFERENCIA_APIS.md.
Etapa 2 do desafio: descoberta das APIs públicas. Antes de codar o pipeline,
crie notebooks/01_exploracao_apis.ipynb que, só com requests:
1. IBGE: liste os períodos de 6579, 5938, 7060 e 4714; mostre a estrutura do
   JSON de 1 chamada de cada uma (6579/9324, 5938/37, 4714 vars 93|6318|614,
   9514 de 1 UF, 7060 com classificação 315[7169,7662]); conte municípios
   e valores especiais ("-", "...", "X"); reproduza o HTTP 500 de all × N6[all].
2. BCB: SGS 432 e 10813 de 1 ano; mostre o erro sem data e com mais de 10 anos.
3. Ao final, uma tabela "confirmado × spec": o que bate e o que diverge.
Me mostre o plano antes de escrever. Não grave nada no banco.
Ao terminar, rode /registrar-prompt.
```

### Prompts de ajuste
Depois do plano, que já trazia a descoberta do `-` na 9514:

```text
Aprovado. Sobre o "-" da 9514: na convenção do IBGE é zero, então registre no notebook
e proponha ajuste na regra S3 (tratar "-" como 0 só na 9514), sem alterar o spec ainda.
Execute e registre o prompt.
```

Depois da entrega do notebook:

```text
Sim, aplique a S3 no spec.md (§5.1 e §5.3) e documente o "-" da 9514 em
docs/REFERENCIA_APIS.md. Corrija também a numeração futura do índice de prompts.
```

## O que a IA entregou
- **Arquivos criados:** `notebooks/01_exploracao_apis.ipynb` (executado, com as saídas salvas) e este registro.
- **Arquivos alterados:** `prompts/README.md` (índice e numeração das próximas etapas); após a aprovação da proposta, `spec.md` (§5.1, S3 no §5.3 e o comentário da coluna `valor` no §4.2) e `docs/REFERENCIA_APIS.md` (pegadinhas 7 e 7b).
- **Comando:** `python -m nbconvert --to notebook --execute --inplace notebooks/01_exploracao_apis.ipynb`, com Python 3.14. Rodou do início ao fim sem erro. Nada foi gravado no banco.
- **Confirmado × spec:** 26 conferências: 21 batem, 3 divergem, 2 não observadas.

| Situação | Tema | O que vimos |
|---|---|---|
| ⚠️ diverge | `-` na 9514 | 219 valores em SP, que a S3 transformaria em `NULL`. Nos 645 municípios, a soma de todas as faixas com `-` = 0 é igual ao Total publicado: é zero |
| ⚠️ diverge | Tempo da 4714 | 0,1 s nesta execução, contra ≈ 14 s na referência. Sem impacto |
| ⚠️ diverge | Corpo do erro do BCB | Traz também a chave `syntax`, além de `error` e `message`. Sem impacto |
| ➖ não observado | `X` | Nenhuma ocorrência nas 7 respostas analisadas |
| ➖ não observado | Nome como `Campinas (SP)` | Só apareceu o formato `Nome - UF` |

- **Proposta para a S3 (aprovada e aplicada no spec em seguida):** na 9514, `-` vira `0`; nas demais tabelas e para `...`, `..` e `X`, continua `NULL`. O SQL e o texto sugeridos estão na seção 3.5 do notebook. Com o `sum()` da S6, nenhum total 60+ de SP muda; com `a + b`, 209 dos 645 municípios virariam `NULL` na regra atual.

## O que precisamos ajustar
- O plano dizia só que valia documentar o `-`. O squad pediu para registrar no notebook e propor a mudança na S3, limitada à 9514.
- O squad aprovou a proposta da S3 e pediu para aplicá-la no `spec.md` e documentá-la em `docs/REFERENCIA_APIS.md`.
- O índice de prompts tinha números repetidos (004 e 005) nas etapas futuras; o squad pediu a correção.
- Outras correções ou rejeições: `<preencher pelo squad>`

## Aprendizado
- Sondar as APIs antes de escrever o plano fez a divergência do `-` aparecer antes do código da silver.
- `<preencher pelo squad>`
