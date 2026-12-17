# Planejamento · registro de uso de IA

**Data:** 13/12/2026 · **Ferramenta:** Claude Code (extensão do VS Code)

Nenhum código foi escrito nem etapa executada nesta fase.

---

## Prompt 1 · Revisar os documentos contra o desafio e os modelos

**Prompt**
> Temos um desafio de dados para entregar, descrito no arquivo "Data Challenge.pdf". Analise bem o arquivo do desafio e compare cada arquivo .md criado com seu respectivo modelo, por exemplo agents.md com AGENTS_MODELO.md, spec.md com SPEC_MODELO.md, CONTEXTO.md com CONTEXTO_MODELO.md, plan.md com PLAN_MODELO.md e prd.md com PRD_MODELO.md. Verifique se cada arquivo segue o padrão que deve seguir e se cada um deles contém o que precisamos para concluirmos o desafio, ou seja, eles precisam seguir minuciosamente as regras contidas no "Data Challenge.pdf" para a entrega. Os arquivos oficiais .md que farão todo o processo, portanto, retire qualquer item que diga para confirmar algo dentro dos arquivos .md, me pergunte por aqui para confirmarmos e coloque no .md a informação correta. Retire a parte que fala sobre planejamento e exploração das APIs, vamos fazer a exploração juntos e colocarmos as informações corretas nos arquivos .md. Não execute nenhuma etapa dos arquivos, a princípio iremos somente refinar o desenvolvimento através deles.

**O que a IA entregou**
- Comparação dos cinco arquivos: faltavam o padrão de commits, os tipos das colunas e os parâmetros reais das APIs; havia muitas pendências; o app publicado aparecia como opcional.
- Testes somente de leitura nas APIs: períodos disponíveis, erro 500 do IBGE em pedidos grandes, datas futuras na série da Selic, respostas 503 do Banco Central.
- Perguntas sobre ranking, anos, normalização, ambiente, banco, n8n, transformações e equipe.
- `prd.md`, `spec.md`, `agents.md`, `CONTEXTO.md` e `plan.md` reescritos.

**O que foi ajustado (decisões do time)**
- Ranking só com municípios de 50 a 500 mil habitantes, pesos 40/30/30. A versão anterior não filtrava e dava 40% à população.
- Crescimento 2024→2026 e PIB 2023 dividido pela população 2024.
- Normalização por percentil.
- UV com `requirements.txt` exportado, Supabase e SQL puro.
- Nomes de engenheiros e prazo retirados, pois o desafio não pede.

**Escolhas da IA ainda não revisadas pelo time**
- Regra "expandir agora ou esperar" (2 de 3 indicadores favoráveis).
- IPCA acumulado em 12 meses, anos da carga inicial, horário do agendamento, formato dos commits e usuário só de leitura no dashboard.

---

## Prompt 2 · n8n local e avaliação

**Prompt**
> Se fizermos o n8n local, conseguimos exportar o workflow e salvar na pasta n8n para a avaliação?
>
> Confirmado, pode trocar para n8n local.

**O que a IA entregou**
- Explicou que o workflow pode ser exportado em JSON e comparou com o n8n Cloud.
- Atualizou os cinco documentos: o workflow passa a executar os scripts Python, com modo de carga incremental.

**O que foi ajustado**
- Substituída a decisão anterior, n8n Cloud, escolhida no Prompt 1.

---

## Prompt 3 · Onde instalar o Node

**Prompt**
> Conseguimos instalar o node no .venv ou precisa estar instalado fisicamente no mac?

**O que a IA entregou**
- É possível com `nodeenv`, mas recomendou o `nvm`, fora da pasta do projeto, que é sincronizada pelo OneDrive.

**O que foi ajustado**
- Nada mudou nos documentos.

---

## Prompt 4 · Avaliador com Windows

**Prompt**
> O spec já diz "n8n instalado neste Mac com Node". E se o avaliador tiver um notebook windows e não um mac?
>
> Sim, pode aplicar a correção no spec.md

**O que a IA entregou**
- Apontou que o comando do workflow escrito por ela só funcionava em Mac e Linux.
- Corrigiu o `spec.md`: comandos com caminhos relativos, inicialização para Mac/Linux e Windows, leitura em UTF-8 e instruções no README.

**O que foi ajustado**
- A pergunta do time revelou a falha. Nada foi testado em Windows.

---

## Prompt 5 · README

**Prompt**
> O README.md será preenchido automaticamente pelo processo?
>
> Pode registrar.

**O que a IA entregou**
- Explicou que o README é escrito na Etapa 6 e depende dos registros desta pasta.
- Criou este arquivo.

**O que foi ajustado**
- Nada até o momento.
