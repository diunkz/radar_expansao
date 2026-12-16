# plan.md · Plano de execução

Uma etapa por vez. Ao terminar, marque [x] e espere o "pode seguir". Detalhes e critérios completos no `spec.md`.

- [x] **Etapa 0 — Ambiente e banco**
  Criar o ambiente UV, `requirements.txt`, `.gitignore`, `.env.example`, `aplicar_sql.py` e o projeto no Supabase.
  Pronto quando: `uv sync` roda e uma consulta ao Supabase responde.

- [x] **Etapa 1 — Camada Bronze** (desafio: etapa 3)
  Ingerir IBGE e BCB em lotes e salvar as respostas como vieram.
  Pronto quando: todas as fontes estão na bronze e rodar de novo não duplica.

- [x] **Etapa 2 — Camada Silver** (desafio: etapa 4)
  Achatar, tipar, tratar ausentes, deduplicar e montar o modelo estrela.
  Pronto quando: 5 regiões, 27 estados, 5.571 municípios e amostras batem com a bronze.

- [x] **Etapa 3 — Camada Gold** (desafio: etapa 5)
  Criar indicadores, ranking e contexto macro.
  Pronto quando: a nota final é recalculável e `gold.validar()` passa.

- [x] **Etapa 4 — Automação n8n** (desafio: etapa 6)
  Workflow semanal no n8n local que executa os scripts e busca só o que é novo.
  Pronto quando: há print de execução com sucesso, falha forçada termina em erro e o JSON está em `n8n/`.

- [x] **Etapa 5 — Dashboard Streamlit** (desafio: etapa 7)
  Ler a gold e publicar no Streamlit Cloud.
  Pronto quando: o link público responde as 8 perguntas do `prd.md`.

- [ ] **Etapa 6 — GitHub, README e apresentação** (desafio: etapa 8)
  Completar o README, revisar segredos, `prompts/` e criar até 6 slides.
  Pronto quando: um clone limpo roda pelo README e todos os entregáveis estão presentes.

Em todas as etapas: commits frequentes e registro em `prompts/`.
