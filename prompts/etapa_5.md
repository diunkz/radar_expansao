# Etapa 5 · registro de uso de IA

**Data:** 15/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

---

## Prompt 1 · Executar a Etapa 5

**Prompt**
> Pode seguir

**O que a IA entregou**
- `sql/03_acesso.sql` e o usuário `radar_leitura`, com senha gerada e guardada em `.streamlit/secrets.toml`, sem ir para o Git. Testado: lê a gold; não lê bronze nem silver e não altera nada.
- `src/app/app.py` (seis abas) e `tests/test_app.py`. 30 testes do projeto passando.

**O que foi ajustado**
- O teste do app vazava o usuário só de leitura para os outros testes (o Streamlit copia os segredos para o ambiente). A permissão bloqueou as gravações; o teste foi isolado.
- Falta publicar e conferir o link. Não testado em Windows.
