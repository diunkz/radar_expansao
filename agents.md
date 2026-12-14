# AGENTS.md — Regras de Desenvolvimento com IA

Este arquivo define as regras que qualquer assistente de IA (Gemini, ChatGPT, Claude) deve seguir ao gerar código, SQL ou documentação para o projeto **Radar de Expansão**.

## 1. Estrutura de Pastas do Repositório
```text
radar-expansao/
├── README.md
├── prd.md                  # Requisitos de negócio e pesos do ranking
├── spec.md                 # Arquitetura, endpoints e schemas das tabelas
├── agents.md               # Este arquivo (regras para a IA)
├── prompts/                # Registro auditável dos prompts por etapa
├── sql/                    # DDLs de criação dos schemas e tabelas (bronze, silver, gold)
├── src/
│   ├── config.py           # Carregamento de .env e conexão com Supabase
│   ├── ingestao/           # Scripts da camada Bronze (IBGE e BCB)
│   ├── transformacao/      # Scripts Silver (modelo estrela) e Gold (ranking/macro)
│   └── app/                # Aplicação Streamlit
├── n8n/                    # Workflow exportado (.json) e prints de execução
├── requirements.txt
├── .env.example
└── .gitignore
```

## 2. Convenções de Nomenclatura
- **Schemas:** `bronze`, `silver`, `gold` (sempre minúsculo).
- **Tabelas:** `snake_case`, em português, com prefixo de papel na Silver (`dim_*`, `fato_*`).
- **Colunas:** `snake_case`, em português, sem acentos (ex.: `pib_per_capita`, `id_municipio`, `score_expansao`).
- **Arquivos Python e funções:** `snake_case` em português ou inglês consistente por módulo, com *type hints* e docstrings curtas.
- **Variáveis de ambiente:** `UPPER_SNAKE_CASE` (ex.: `SUPABASE_DB_URL`).

## 3. O que a IA SEMPRE deve fazer
1. **Respeitar `prd.md` e `spec.md`:** Antes de sugerir qualquer código, validar se os nomes de tabelas, colunas, pesos do ranking e endpoints batem exatamente com o `spec.md` e o `prd.md`.
2. **Garantir idempotência:** Todo script de carga (`silver` e `gold`) deve poder ser executado várias vezes sem duplicar registros (`ON CONFLICT DO UPDATE` ou `TRUNCATE + INSERT` controlado na Gold).
3. **Respeitar limites das APIs:** Sempre dividir chamadas do IBGE por lotes (`ano` × `UF`) e chamadas do BCB em janelas menores que 10 anos, com `timeout` e tratamento de erro (`try/except`).
4. **Escrever código modular:** Separar lógica de extração, transformação e acesso ao banco em funções pequenas e testáveis.
5. **Sinalizar divergências:** Se uma mudança pedida alterar o modelo de dados ou os pesos do ranking, avisar explicitamente que `prd.md` ou `spec.md` precisam ser atualizados.

## 4. O que a IA NUNCA deve fazer
1. **Nunca apagar ou sobrescrever histórico da camada `bronze`:** A Bronze é *append-only* (cofre de auditoria).
2. **Nunca transformar dados na ingestão:** A Bronze salva o JSON exato retornado pela API. Limpeza de `"-"`, `"..."` e conversão de tipos acontecem apenas na `silver`.
3. **Nunca colocar credenciais no código:** Nenhuma senha, token ou URL do Supabase *hardcoded*. Usar sempre `os.getenv(...)` via `.env`.
4. **Nunca pedir todos os municípios e anos do IBGE em uma única requisição.**
5. **Nunca criar tabelas na `gold` sem propósito ligado às perguntas do `prd.md`.**

## 5. Padrão de Commits (Conventional Commits)
Usar prefixos claros e em português:
- `docs:` documentação (`prd.md`, `spec.md`, `agents.md`, `prompts/`, `README.md`)
- `feat:` nova funcionalidade (ex.: `feat: adiciona ingestão em lotes do PIB municipal do IBGE`)
- `fix:` correção de bug (ex.: `fix: trata valores "..." como NULL na camada silver`)
- `refactor:` melhoria de código sem mudar comportamento
- `chore:` configuração, dependências, `.gitignore`, export do n8n

## 6. Protocolo de Uso em IAs na Web
Ao iniciar um novo chat para implementar uma etapa:
1. Enviar o `agents.md` + o trecho relevante do `spec.md`.
2. Pedir um módulo por vez (ex.: primeiro `ingestao/ibge.py`, depois `ingestao/bcb.py`).
3. Após validar o código, registrar o prompt usado, o resultado e os ajustes manuais na pasta `prompts/`.