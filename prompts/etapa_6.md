# Etapa 6 · registro de uso de IA

**Data:** 15/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

---

## Prompt 1 · Executar a Etapa 6

**Prompt**
> O projeto vai passar pela análise da equipe e depois subiremos para a main, pode deixar essa parte conosco.
> O formato dos slides é para atender tanto quem usa PowerPoint como Google Slides.
> Pode seguir com a etapa 6

**O que a IA entregou**
- `README.md`, capturas do app em `docs/imagens/` e `apresentacao/radar_expansao.pptx` com 6 slides.
- Busca por credenciais nos arquivos e no histórico do Git: nada encontrado.
- Clone limpo seguindo o README: `uv sync`, SQL, ingestão, transformações, 30 testes e app no ar; `requirements.txt` igual ao `uv.lock`.

**O que foi ajustado**
- Nas capturas, o PIB per capita aparecia com três casas decimais; a exibição no app passou a usar reais inteiros.
- Não testado: Windows, um projeto Supabase novo e a importação no Google Slides.
- Na revisão pelos critérios de avaliação: o "Como rodar" do `spec.md` passou a citar o `03_acesso.sql`, e o README ganhou o aviso sobre o e-mail do Streamlit e a consulta de rastreio da gold até a bronze.
