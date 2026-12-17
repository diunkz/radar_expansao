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
- O Streamlit Cloud exige admin no repositório, que é de conta pessoal: o dono publicou o app.
- Primeira publicação, em 15/12, pela branch `feat/radar_expansao_paula` (aberta sem login; a IA conferiu a primeira tela; filtros e demais abas foram testados localmente).
- Depois, a pedido do time, o app passa a ser publicado pela `main`, em https://radar-expansao-21008.streamlit.app/.
- Não testado em Windows.
- Depois da entrega, a pedido: o PIB na aba Municípios passou de `(R$ mil)` para `(R$)` abreviado (`bi`/`mi`), só na exibição.
