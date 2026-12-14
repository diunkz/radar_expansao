# Etapa 1 — Planejamento com IA (`prd.md`, `spec.md`, `agents.md`)

## Ferramenta utilizada
- Gemini (Web)

## Objetivo da etapa
Estruturar toda a documentação de negócio, arquitetura técnica e regras de governança para IA antes de escrever qualquer linha de código do projeto Radar de Expansão.

## Prompt enviado
> Enviei a descrição completa do desafio (Radar de Expansão — Bússola Pública) e solicitei apoio para construir `prd.md`, `spec.md`, `agents.md` e a estrutura inicial da pasta `prompts/`.
> Em seguida, defini as premissas do projeto:
> - **Cliente:** Rede de farmácias focada em cidades médias em crescimento.
> - **Escopo geográfico:** Brasil inteiro (5.570 municípios) com filtros por estado/região.
> - **Banco de dados:** Supabase (PostgreSQL) com schemas `bronze`, `silver` e `gold`.
> - **Orquestração:** n8n com abordagem robusta (agendamento semanal + check incremental + execução dos scripts Python).
> - **Fluxo de IA:** Ferramentas web (Gemini/ChatGPT/Claude).

## O que a IA entregou
1. **`prd.md`:** Definiu a cliente fictícia (Rede VitaFarma), as 5 perguntas de negócio e a fórmula do `score_expansao` com 4 critérios ponderados (30% faixa 50k–500k, 30% crescimento populacional, 25% PIB per capita, 15% PIB total), além do tratamento explícito da defasagem entre PIB e população.
2. **`spec.md`:** Entregou o diagrama de arquitetura em Mermaid, a tabela de endpoints IBGE/BCB, a estratégia de lotes por `ano × UF` para evitar falhas na API do IBGE, o modelo estrela na `silver`, as 3 tabelas da `gold` e o fluxo incremental no n8n.
3. **`agents.md`:** Estruturou o mapa de pastas, convenções de nomenclatura, regras obrigatórias/proibições e um protocolo prático para uso de IAs na web.

## O que eu revisei / ajustei manualmente
- [ ] Conferir se os pesos do ranking no `prd.md` refletem exatamente a narrativa que vou apresentar no pitch final.
- [ ] Validar os códigos dos agregados/variáveis do IBGE (6579/9324, 5938/37, 7060/63) e séries do BCB (432 e 10813) na Etapa 2 (exploração das APIs).
- [ ] Ajustar o nome da cliente fictícia (Rede VitaFarma) caso queira outro nome no repositório.