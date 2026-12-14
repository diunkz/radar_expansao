# 010 — Etapa 5: gold, com ranking, semáforo e checagens (T07)

| | |
|---|---|
| **Data** | 13/12/2026 |
| **Etapa do desafio** | 5 — Gold |
| **Ferramenta** | Claude Code (extensão do VS Code) |
| **Quem conduziu** | `<preencher pelo squad>` |
| **Commits relacionados** | `d19a5f6` `ddfd1a2` |

## Prompt
O plano foi pedido no "ok" da T06 (prompt 009): "Push ao terminar e siga para o plano da T07."

### Prompts de ajuste (o "ok" do plano)
```text
Sim, implemente a T07 com os quatro ajustes e grave a gold no dev. Push ao terminar.
Na T08, traga 2–3 opções para o efeito royalties com o impacto no Top 10 de cada uma.
Por exemplo: limitar o PIB per capita no percentil 90, usar o VAB sem indústria (5938)
ou excluir cidades com PIB pc acima de 3× a mediana da UF. Recomende uma, sem mudar o
PRD antes do meu ok.
```
Os quatro ajustes vieram do plano da IA: anos lidos do dado, mês fechado pela data de São Paulo, `nota_base` sem arredondar e 60+ do Brasil em 15,8% na Q6.

## O que a IA entregou
- **Arquivos:** `R30__fn_carregar_gold.sql`, `executar.py`, `validacoes.py`, `pipeline.py`, `tests/test_gold.py` e `tests/test_transformacao.py`.
- **No dev, com a regra daquele momento (PRD v1.2):** 634 cidades elegíveis, 103 com alerta de diluição, 15 checagens ok e semáforo Neutro em nov/2026.
- **Top 5 daquele momento:** Maricá-RJ, Balneário Camboriú-SC, Volta Redonda-RJ, Itajaí-SC e Cabo Frio-RJ. A T08 mudou a regra e este resultado **não vale mais**.
- **Conferência:** indicadores, notas, posições e macro recalculados em Python, fora do SQL, com 0 diferenças nos 5.571 municípios.

## O que precisamos ajustar
**O revisor achou dado errado que passaria por todas as checagens.** Ele trocou pesos, inverteu sinais e apagou filtros numa cópia, e nada acusava. Foi corrigido:
- A Q14 refaz a nota a partir dos pesos, e a Q9 refaz as variações do macro e cobra semáforo em dia.
- A função para, sem trocar a gold, se faltar peso, faixa ou penalidade, ou se o ranking sair vazio.
- Prova: 9 erros plantados no dev, em transações desfeitas, e os 9 foram pegos.

**Erro da IA:** a checagem Q6 misturava dois tipos de número e quebrou no banco real. O teste pegou junto.

**Problema de negócio que os números mostraram:** Maricá liderava por causa do petróleo, com PIB de R$ 656 mil por pessoa. O squad pediu opções antes de mudar o PRD, e a decisão ficou para a T08.

**Não provado na hora:** o pipeline desde as APIs. O Banco Central respondia 502 e 503; o pipeline parou com erro e não mexeu na gold.

Outras correções ou rejeições do squad: `<preencher pelo squad>`

## Aprendizado
- Checagem boa é a que falha quando se planta o erro.
- Nota certa na conta pode estar errada no negócio: vale olhar o Top 10 cidade a cidade.
- `<preencher pelo squad>`
