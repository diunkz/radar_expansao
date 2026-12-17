# agents.md · Regras da casa

## 0. Antes de QUALQUER tarefa
1. **Leia o `CONTEXTO.md` inteiro.** Sempre, mesmo que já o tenha lido nesta sessão.
2. Leia o `prd.md` e a etapa pedida no `spec.md`.
3. Se algo conflitar: **CONTEXTO.md > spec.md > prd.md**. Avise sobre o conflito.
4. Se faltar informação, **pergunte no chat**. Não presuma e não escreva "a definir" nos documentos.

## 1. Como trabalhamos aqui
- **Uma etapa por vez.** Só execute a etapa pedida. Nunca adiante a próxima.
- Antes de codar, escreva um plano curto (máx. 5 linhas) com os arquivos que vai criar ou alterar.
- **Você mesmo** cria os arquivos, aplica o SQL no banco (pelo MCP do Supabase ou por `src/transformacao/aplicar_sql.py`) e roda as validações. Não peça para o usuário rodar. O que só der para fazer em um site (criar conta, publicar o app, importar o workflow) você explica passo a passo.
- Ao terminar a etapa:
  1. rode os **critérios de aceite** (spec.md) e mostre o resultado;
  2. atualize o `CONTEXTO.md` (estado e decisões) e marque `[x]` no `plan.md`;
  3. registre os prompts da etapa em `prompts/`;
  4. **pare** e espere a aprovação.
- Nunca diga que algo foi executado, testado ou publicado sem evidência.

## 2. Stack (não troque sem perguntar)
- Python 3.12 · UV · `requests` · `psycopg[binary]` · `python-dotenv` · `streamlit`
- Desenvolvimento: `pytest`, `ruff`
- Banco: PostgreSQL no **Supabase**. Silver e gold em **SQL puro**.
- Automação: **n8n local** (Node). Deploy: **Streamlit Cloud**.
- Biblioteca nova: perguntar antes. Depois de `uv add`, exportar o `requirements.txt` (comando no spec.md).

- **MCP do Supabase:** só no desenvolvimento, para aplicar os arquivos de `sql/` e validar. Nunca aplique SQL que não esteja salvo no repositório, nem crie dependência do MCP em código, n8n ou Streamlit.

## 3. Estrutura de pastas
```
radar_expansao/
├── README.md            apresentação do projeto e como rodar
├── prd.md               o que o cliente quer
├── spec.md              como construir
├── agents.md            regras para a IA
├── CONTEXTO.md          memória viva: estado, regras e decisões
├── plan.md              etapas e progresso
├── prompts/             registro do uso de IA
├── src/
│   ├── ingestao/        chamadas às APIs → bronze
│   ├── transformacao/   aplicar_sql.py
│   └── app/             dashboard Streamlit
├── sql/                 00_bronze · 01_silver · 02_gold · 03_acesso
├── n8n/                 workflow exportado e print da execução
├── tests/               testes das regras S e G
├── pyproject.toml · uv.lock · requirements.txt
└── .env.example · .gitignore
```

## 4. Convenções de nomes e código
- Português, `snake_case`, sem acentos em tabelas, colunas, arquivos e funções. Exceção: as colunas de `bronze.api_responses`, que seguem o spec.md.
- Schemas: `bronze`, `silver`, `gold`.
- Tabelas: `dim_<entidade>` e `fato_<assunto>` na silver.
- Arquivos SQL numerados pela ordem de execução: `00_bronze.sql`.
- Funções começam com verbo: `registrar`, `atualizar`, `validar`. Pequenas, sem comentários óbvios.
- Nomes de arquivo em referências exatamente como estão no disco (`prd.md`, não `PRD.md`).
- SQL **idempotente**: `create schema if not exists`, `create table if not exists`, `create or replace function`.
- Toda linha que aplica regra de transformação leva `-- S<n>` ou `-- G<n>`.

## 5. APIs e falhas
- Usar apenas os endpoints e parâmetros do spec.md. Para um novo, testar antes e atualizar o spec.md.
- Timeout, `try/except` e tentativas limitadas em toda chamada.
- Validar status HTTP e se o corpo é JSON.
- Falha de uma etapa nunca pode aparecer como sucesso.

## 6. Commits
- Formato: `tipo(escopo): descrição no imperativo`, em português.
- Tipos: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.
- Escopos: `bronze`, `silver`, `gold`, `n8n`, `app`, `docs`.
- Exemplo: `feat(bronze): adiciona ingestão do PIB municipal`.
- Um commit por mudança coerente, ao longo de todo o projeto. Nunca um único "projeto final".
- Commit e push só quando o usuário pedir ou aprovar.

## 7. Testes
- Toda regra S e G alterada tem teste.
- Comparar amostras da silver com o payload da bronze.
- Se um teste não puder rodar, dizer o motivo; não marcar como aprovado.

## 8. Uso de IA
- Para cada prompt principal, em `prompts/etapa_<n>.md`: **o prompt**, **o que a IA entregou** e **o que foi ajustado**.
- Revisar toda saída de IA, em especial endpoints, unidades, períodos e cálculos.

## 9. Proibido
- Credencial no código, em markdown, em log ou no JSON do n8n. Tudo vem do `.env` ou do cofre de credenciais.
- Alterar ou apagar dados da `bronze`.
- Transformar dado na ingestão.
- Alterar tabelas, colunas, pesos ou fórmula sem atualizar `spec.md`, `prd.md` e `CONTEXTO.md`.
- Inventar endpoint, período, coluna ou regra.
- Trocar valor ausente por zero.
- Chamar PIB per capita de renda ou poder de compra.
- Colocar Selic, dólar ou IPCA na nota municipal.
- Duplicar regras de transformação no n8n ou no Streamlit.
- Avançar de etapa sem aprovação.

## 10. Definição de pronto
Critérios de aceite passando **e** `CONTEXTO.md` atualizado. Sem os dois, a etapa não terminou.
