---
description: Roda os portões de qualidade (ruff, pytest e checagens de dados) e resume o resultado
argument-hint: "[opcional: rapido | completo]"
---

Rode os portões de qualidade do projeto (modo: $ARGUMENTS; se vazio, `rapido`) e mostre a saída real, resumida.

Se `ruff`, `pytest` ou `python` não estiverem no PATH (a `.venv` não fica ativa no terminal da IA), use os da `.venv`: `.venv/Scripts/…` no Windows, `.venv/bin/…` no Linux/Mac.

1. `ruff check .` e `ruff format --check .`
2. `pytest -q`
3. Se o modo for `completo`, ou se a tarefa mexeu em SQL, ingestão ou transformação:
   - `python -m src.banco.migrar --status` (nada pendente; nenhum checksum divergente)
   - `python -m src.transformacao.validacoes` (Q1–Q15) **no alvo dev**
4. Se mexeu no app: `python -c "import ast,sys; ast.parse(open('src/app/app.py',encoding='utf-8').read())"` e lembre de abrir `streamlit run src/app/app.py`.

Responda com uma tabela: portão · ✅/❌ · detalhe (1 linha). Se algo falhar, mostre o erro e proponha a correção, mas **não** corrija sem eu pedir. Nunca rode contra o banco oficial neste comando.
