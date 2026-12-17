# Etapa 3 · registro de uso de IA

**Data:** 15/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

---

## Prompt 1 · Executar a Etapa 3

**Prompt**
> Pode seguir

**O que a IA entregou**
- `sql/02_gold.sql` (três tabelas, `gold.atualizar()` e `gold.validar()` com G1 a G12).
- `tests/test_gold.py`: regras G1 a G12 com dados controlados e rollback. 28 testes do projeto passando.
- Critérios de aceite: 5.571 municípios; 638 no ranking, entre 50.040 e 491.987 habitantes; nota recalculável; 638 posições distintas; quatro indicadores no contexto macro.

**O que foi ajustado**
- Um teste da própria IA tinha a conta errada (nota esperada 55, correta 70). Corrigida a expectativa; o SQL não mudou.
- Não testado em Windows.
