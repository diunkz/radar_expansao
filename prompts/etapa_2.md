# Etapa 2 · registro de uso de IA

**Data:** 15/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

---

## Prompt 1 · Executar a Etapa 2

**Prompt**
> Pode seguir

**O que a IA entregou**
- `sql/01_silver.sql` (seis tabelas, `silver.converter_numero` e `silver.atualizar()` com S1 a S8).
- `tests/test_silver.py`: regras S1 a S8, com rollback ao final de cada teste. 15 testes do projeto passando.
- Critérios de aceite: 5 regiões, 27 estados, 5.571 municípios; população 2024 de Boa Esperança do Norte nula; nenhuma data futura; 5 valores iguais aos do payload; contagens iguais após rodar de novo.

**O que foi ajustado**
- Nada até o momento. Não testado em Windows.
