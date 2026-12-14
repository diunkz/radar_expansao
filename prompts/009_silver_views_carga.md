# 009 — Etapa 4: silver, do JSON ao modelo estrela (T06)

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 4 — Silver |
| **Ferramenta** | Claude Code (extensão do VS Code) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `e07c962` `542596d` `d8d5fc2` |

## Prompt
O plano foi pedido no "ok" da T05 (prompt 008): "Ao terminar, faça push e siga para o plano da T06."

### Prompts de ajuste (o "ok" do plano)
```text
Sim: implemente a T06 com os quatro ajustes, restrinja o aviso do BCB ao dólar em
janeiro (resto = erro) e grave a silver no dev. Push ao terminar e siga para o plano da T07.
```
Os quatro ajustes vieram do plano da IA: abrir o JSON antes de agrupar, usar a data de São Paulo na Selic, criar a checagem Q16 (ano pela metade) e registrar que um valor do IBGE que muda e volta não é percebido.

## O que a IA entregou
- **Arquivos:** `R10__silver_views.sql`, `R20__fn_carregar_silver.sql`, `src/transformacao/executar.py`, `validacoes.py`, `pipeline.py`, `tests/test_silver.py` e `tests/test_validacoes.py`.
- **No dev:** 5 regiões, 27 UFs, 5.571 municípios, 261.812 linhas municipais e 4.614 macro. Rodar de novo: 0 inseridas e 0 atualizadas.
- **Conferência:** as linhas municipais foram recalculadas em Python, fora do SQL, com 0 diferenças.
- **Portões:** 7 checagens e 345 testes passam.

## O que precisamos ajustar
**Erros que só o banco real mostrou:**
- O SQL do spec §5.1 estourou o disco temporário do Supabase (`No space left on device`). Corrigido com `offset 0` nas views.
- A primeira versão da carga levava 49 s, perto do corte de 2 min, porque reabria o JSON para cada indicador. Abrindo uma vez só, caiu para 11 s. Aumentar a memória, a primeira tentativa, piorou.

**O revisor achou:**
- A Q16 só via ano pela metade; passou a acusar também ano faltando.
- Quatro pontos para a T09 e a T11, registrados em `docs/TAREFAS.md`.

**O squad decidiu:** restringir o aviso do BCB ao dólar em janeiro.

Outras correções ou rejeições do squad: `<preencher pelo squad>`

## Aprendizado
- SQL de documento é hipótese até rodar no banco de verdade, com o volume de verdade.
- O banco usa UTC: depois das 21h, "hoje" já é amanhã.
- `<preencher pelo squad>`
