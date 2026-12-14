# Ambientes do banco: dev (testes) × oficial (entrega)

> **Regra:** o código não conhece nenhum projeto Supabase. Quem escolhe o banco é a variável **`SUPABASE_ALVO`** (`dev` ou `oficial`). Trocar de projeto = trocar essa variável e reaplicar as migrations. Nenhuma senha em arquivo versionado.

| Alvo | Para quê | Projeto Supabase | Quem usa |
|---|---|---|---|
| `dev` | Testes, backfills repetidos, experimentos | Projeto pessoal de cada um (ex.: o do Diego) | Cada pessoa, localmente |
| `oficial` | Entrega: n8n agendado, app publicado, prints, pitch | Projeto do grupo (criado pela dona do projeto oficial, região São Paulo) | Pipeline final, n8n, Streamlit Cloud |

Os dois projetos devem estar na **mesma região (São Paulo, sa-east-1)** e no mesmo plano, para não haver diferença de comportamento.

---

## 1. Onde cada peça lê a conexão

| Peça | De onde lê | Como troca de alvo |
|---|---|---|
| Python (`src/`) | `.env` local (nunca versionado), variáveis com prefixo `DEV_` e `OFICIAL_` | `SUPABASE_ALVO=oficial` no `.env` **ou** `--alvo oficial` na linha de comando |
| Migrations (`python -m src.banco.migrar`) | mesmo `.env` | `--alvo dev` / `--alvo oficial` (no oficial exige `--confirmar-oficial`) |
| n8n | Credencial Postgres **"Supabase Radar"** (guardada no n8n, nunca no JSON exportado) | Editar os campos da credencial (host, usuário, senha). Os nós continuam iguais |
| Streamlit local | `.streamlit/secrets.toml` (nunca versionado) com as seções `[connections.dev]` e `[connections.oficial]` e a chave `alvo` | Mudar `alvo = "oficial"` |
| Streamlit Cloud | *Settings → Secrets* do app publicado | Só existe o oficial: colar a seção `[connections.oficial]` e `alvo = "oficial"` |

### Formato do `.env` (copiar de `.env.example`)
```dotenv
SUPABASE_ALVO=dev

DEV_PROJECT_REF=<ref do seu projeto>
DEV_POOLER_HOST=<copiar do painel, ex.: aws-0-sa-east-1.pooler.supabase.com>
DEV_DB_PASSWORD=<senha do seu projeto>

OFICIAL_PROJECT_REF=<ref do projeto do grupo>
OFICIAL_POOLER_HOST=<copiar do painel do projeto do grupo>
OFICIAL_DB_PASSWORD=<senha do projeto do grupo>
```
- `src/comum/config.py` monta a URL a partir das partes (`postgresql+psycopg2://postgres.<ref>:<senha codificada>@<host>:5432/postgres?sslmode=require`), codificando a senha com `urllib.parse.quote(senha, safe="")`. Por isso **não é preciso codificar caracteres especiais da senha à mão**.
- O host do pooler muda de projeto para projeto (`aws-0-…` ou `aws-1-…`): **sempre copie do painel** (*Connect → Session pooler*).
- Quem só trabalha no oficial pode deixar o bloco `DEV_` vazio, e vice-versa.

### Formato do `.streamlit/secrets.toml` (local)
```toml
alvo = "dev"

[connections.dev]
url = "postgresql://app_leitura.<ref_dev>:<senha_codificada>@<host_dev>:5432/postgres?sslmode=require"

[connections.oficial]
url = "postgresql://app_leitura.<ref_oficial>:<senha_codificada>@<host_oficial>:5432/postgres?sslmode=require"
```
O app abre a conexão com `st.connection(st.secrets.get("alvo", "oficial"), type="sql")`. Aqui a senha vai dentro da URL: se tiver caractere especial (`@ : / ? # %`), codifique (ex.: `python -c "import urllib.parse;print(urllib.parse.quote('SENHA', safe=''))"`), ou use uma senha só com letras e números para o `app_leitura`.

---

## 2. Migrations versionadas e idempotentes

```
src/banco/
├── migrar.py                     # aplica as migrations no alvo escolhido
└── sql/
    ├── migracoes/                # VERSIONADAS: aplicadas uma vez por banco, em ordem
    │   ├── V001__schemas.sql
    │   ├── V002__bronze.sql
    │   ├── V003__silver_tabelas.sql
    │   ├── V004__gold_tabelas.sql
    │   ├── V005__renda_das_familias_e_regiao_do_cliente.sql
    │   └── V00N__<mudanca>.sql   # mudança de tabela = arquivo NOVO, nunca editar um antigo
    └── repetiveis/               # REPETÍVEIS: reaplicadas sempre que o conteúdo muda
        ├── R10__silver_views.sql
        ├── R11__silver_seeds.sql         # dim_indicador, calendário, capitais (upsert)
        ├── R12__gold_seeds.sql           # metodologia_ranking v1.3 (upsert)
        ├── R20__fn_carregar_silver.sql
        ├── R30__fn_carregar_gold.sql
        └── R90__permissoes_app.sql       # grants do app_leitura (sem senha)
```

**Regras**
1. **Tudo idempotente:** `create schema/table/index if not exists`, `create or replace view/function`, seeds com `insert ... on conflict do update`, `alter table ... add column if not exists`. Rodar duas vezes no mesmo banco não muda nada.
2. **Controle por banco:** `migrar.py` cria `meta.migracoes (arquivo, tipo, checksum, aplicado_em, aplicado_por)` e grava cada arquivo aplicado.
   - `V…` já aplicada e com o **mesmo checksum** → pula.
   - `V…` já aplicada com **checksum diferente** → **para com erro**: alguém editou uma migration antiga. Crie um `V` novo.
   - `R…` → reaplica quando o checksum muda (e sempre que se usar `--forcar-repetiveis`).
3. **Uma transação por arquivo**; erro → rollback daquele arquivo e para.
4. **Nada de senha nem de ref de projeto nos `.sql`.** A senha do `app_leitura` é definida à mão em cada projeto (passo 3.4).
5. **Nunca `drop` de dados da bronze** em migration (bronze é append-only).

**Comandos**
```bash
python -m src.banco.migrar --alvo dev --status          # o que já foi aplicado e o que falta
python -m src.banco.migrar --alvo dev                   # aplica no dev
python -m src.transformacao.executar --alvo dev         # logo depois: recalcula a gold com a metodologia nova
python -m src.banco.migrar --alvo oficial --confirmar-oficial
```
`migrar.py`, `pipeline.py` e `validacoes.py` sempre imprimem no início: `ALVO: oficial (ref ab…yz)`. No oficial, comandos que **escrevem** exigem `--confirmar-oficial`.

---

## 3. Passo a passo: trocar do dev para o oficial

> Leva ~15 min + o tempo do backfill. Fazer **depois** que o pipeline rodou verde no dev.

1. **Pedir à dona do projeto oficial**: o *project ref*, o host do **Session pooler** e a senha do banco, por canal privado (nunca no grupo, no GitHub ou num prompt).
2. **Preencher o bloco `OFICIAL_` do `.env`** e conferir: `python -m src.comum.testar_conexao --alvo oficial` (imprime a versão do Postgres e o alvo).
3. **Aplicar as migrations:** `python -m src.banco.migrar --alvo oficial --status` e depois `python -m src.banco.migrar --alvo oficial --confirmar-oficial`.
4. **Criar a senha do `app_leitura` no oficial** (uma vez, no *SQL Editor* do painel): `alter role app_leitura with password '<senha forte>';`. Guardar no gerenciador de senhas.
5. **Carregar os dados:** `python -m src.pipeline --modo backfill --alvo oficial --confirmar-oficial` e depois `python -m src.transformacao.validacoes --alvo oficial` (Q1–Q17 ✅).
6. **n8n:** em *Credentials → Supabase Radar*, trocar host, usuário (`postgres.<ref_oficial>`) e senha, colar o certificado (CA) do Supabase e **desligar Ignore SSL Issues** (`n8n/README.md` §2) → *Test* → salvar. Rodar o workflow uma vez manualmente e tirar o print verde.
7. **Streamlit Cloud:** em *Settings → Secrets*, colar `alvo = "oficial"` e a seção `[connections.oficial]` → *Reboot app*.
8. **Local:** deixar `SUPABASE_ALVO=dev` no `.env` para não escrever no oficial por engano.

**Voltar para o dev** é o caminho inverso: `SUPABASE_ALVO=dev` (ou `--alvo dev`), credencial do n8n apontando para o dev, `alvo = "dev"` no `secrets.toml`.

## 4. Checklist de segurança
- [ ] `.env`, `.env.*` (menos `.env.example`) e `.streamlit/secrets.toml` no `.gitignore`.
- [ ] `git log -p | grep -iE "password|senha|pooler.supabase.com:.*@"` sem resultado.
- [ ] Export do n8n sem senha (só o nome da credencial).
- [ ] Nenhum `project_ref` ou host fixo em `.py`, `.sql`, notebook ou prompt registrado.
- [ ] O app usa `app_leitura` (só `SELECT` na gold), nunca `postgres` nem `service_role`.
