# 008 — Etapa 3: cliente do Banco Central e carga completa (T05)

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 3 — Bronze |
| **Ferramenta** | Claude Code (extensão do VS Code) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `2986e8e` `e627c66` · ajuste feito na T06: `e07c962` |

## Prompt
```text
/tarefa T05
```

### Prompts de ajuste (o "ok" do plano)
```text
Sim, implemente a T05 com os três ajustes e grave no dev, mas continue na feat/radar-v1.2
(sem branch nova). Ao terminar, faça push e siga para o plano da T06.
```
Os três ajustes vieram do plano da IA: data final do BCB sempre em 31/12 (a data faz parte da chave da bronze), série sem dados tratada como aviso e total de chamadas corrigido de 85 para 96.

## O que a IA entregou
- **Arquivos:** `src/ingestao/cliente_bcb.py`, `src/pipeline.py`, `src/ingestao/backfill.py` (carga completa num lote só), `src/ingestao/catalogo.py` e `tests/test_backfill.py`.
- **`python -m src.pipeline --modo backfill` no dev:** 96 respostas na bronze. Foram 93 novas na primeira rodada (3 já existiam) e 0 nas duas seguintes.

| Fonte | Respostas |
|---|---|
| IBGE: localidades, população, PIB | 3, 22, 22 |
| IBGE: Censo, Censo por idade, IPCA | 1, 27, 7 |
| BCB: Selic, dólar | 7, 7 |

- **Portões:** `ruff` limpo e `pytest` com 311 testes.

## O que precisamos ajustar
**O squad mudou:**
- Seguir na `feat/radar-v1.2`, e não na branch nova que a IA propôs.
- Depois da entrega, "sem dados" passou a ser aviso **só para o dólar e só em janeiro**. A IA tinha deixado valer para o ano todo, e uma falha do BCB em dezembro passaria como sucesso (`e07c962`).

**O revisor `revisor-dados-sql` achou, e foi corrigido antes do commit:**
- Com a API do IBGE instável, a carga não desistia: até 3.062 chamadas num caso simulado.
- A causa do erro vinha no fim da mensagem e era cortada no log.
- O texto prometia que 31/12 evitaria linhas novas, mas o dólar ainda ganha uma versão do ano a cada dia útil com cotação.

**Teste que não provava nada:** o da API instável usava UFs vizinhas e passava mesmo sem a correção. Foi trocado e conferido que falha sem ela.

Outras correções ou rejeições do squad: `<preencher pelo squad>`

## Aprendizado
- Testar a API antes do plano mudou o desenho: o BCB responde 404, e não lista vazia, quando não há dado.
- `<preencher pelo squad>`
