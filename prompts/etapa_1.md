# Etapa 1 · registro de uso de IA

**Data:** 15/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

---

## Prompt 1 · Executar a Etapa 1

**Prompt**
> Pode seguir

**O que a IA entregou**
- `sql/00_bronze.sql` (schemas, tabela, `bronze.registrar` e `bronze.ultimos_periodos`), aplicado duas vezes pelo `aplicar_sql.py`.
- `src/ingestao/ingerir.py` e `tests/test_ingestao.py` (5 testes, sem rede).
- Falha forçada em `/localidades/regioes`: registrada como erro, saída com código 1.
- Carga inicial: 14 respostas, 0 falhas. Repetida: nenhuma linha nova.
- Incremental: a 1ª execução gravou 4 linhas (2 consultas de períodos e 2 séries do BCB com nova janela de datas); a 2ª não gravou nada.

**O que foi ajustado**
- Nada até o momento. Não testado em Windows nem a chegada de um período novo do IBGE na API real.
