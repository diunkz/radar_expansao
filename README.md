# 📍 Radar de Expansão

Triagem de municípios para novas unidades de uma rede de farmácias, com dados públicos do IBGE e do Banco Central.

**Dashboard publicado:** https://diunkz-radar-expansao-srcappapp-featradar-expansao-paula-gd3mc7.streamlit.app/

## O problema

A consultoria **Bússola Pública** atende uma **rede de farmácias** que escolhe onde abrir novas unidades por percepção local e indicação. Não há critério único para comparar os 5.571 municípios do país, e os dados públicos chegam em formatos e periodicidades diferentes.

## A solução

Um pipeline bronze → silver → gold, atualizado pelo n8n, e um dashboard que mostra um ranking explicável de municípios médios em crescimento e o momento econômico.

- **Quem entra:** municípios de 50 mil a 500 mil habitantes, com os três critérios disponíveis (638).
- **Nota:** 40% crescimento populacional (2024 → 2026), 30% PIB per capita (PIB 2023 ÷ população 2024) e 30% população (2026). Cada critério vale de 0 a 100 pelo percentil.
- **Expandir agora ou esperar:** expandir quando pelo menos 2 entre Selic, IPCA 12 meses e dólar caíram em 12 meses. Eles não entram na nota.

**Resultado com os dados de 15/12/2026**

| posição | município | nota |
|---:|---|---:|
| 1 | Itajaí (SC) | 96,00 |
| 2 | Parauapebas (PA) | 93,78 |
| 3 | São José dos Pinhais (PR) | 90,99 |
| 4 | Rio Verde (GO) | 89,95 |
| 5 | Chapecó (SC) | 89,28 |

Recomendação para 11/2026: **esperar**.

**Limitações:** é uma triagem de municípios, não a escolha de um endereço nem uma decisão de investimento. PIB per capita não é renda nem poder de compra. Concorrentes, aluguel, fluxo de pedestres, logística e dados internos da rede ficam de fora.

## Arquitetura

```
API IBGE ──┐
           ├─► bronze.api_responses ─► silver (estrela) ─► gold ─► Streamlit
API BCB  ──┘        (cru, jsonb)       silver.atualizar()  gold.atualizar()

Carga inicial: scripts Python · Carga semanal: n8n local executando os mesmos scripts
```

| parte | escolha |
|---|---|
| Ingestão | Python 3.12 e `requests` |
| Banco | PostgreSQL no Supabase; transformações em SQL puro |
| Automação | n8n local, toda segunda às 06:00 (America/Sao_Paulo) |
| Dashboard | Streamlit Cloud, com usuário só de leitura da gold |

## Rastrear um número da gold até a bronze

Cada valor da silver guarda o `bronze_id`, a resposta original da API. Esta consulta, no **SQL Editor** do Supabase, mostra a origem dos dados do 1º colocado:

```sql
select r.municipio, f.indicador, extract(year from f.data) as ano, f.valor,
       f.bronze_id, b.endpoint, b.ingested_at
from gold.ranking_expansao r
join silver.fato_indicador_municipal f
  on f.municipio_id = r.municipio_id
 and ((f.indicador = 'populacao'
       and extract(year from f.data) in (r.ano_inicial, r.ano_populacao_pib, r.ano_populacao))
   or (f.indicador = 'pib' and extract(year from f.data) = r.ano_pib))
join bronze.api_responses b on b.id = f.bronze_id
where r.posicao = 1
order by f.indicador, ano;
```

## O dashboard

![Visão geral](docs/imagens/visao_geral.png)
![Ranking com filtros](docs/imagens/ranking.png)
![Economia](docs/imagens/economia.png)

## A automação

![Execução do n8n com sucesso](n8n/execucao_sucesso.png)

## Como rodar com o seu próprio banco

Testado em **macOS**. **Não foi testado em Windows nem em Linux.**

### Pré-requisitos

- [UV](https://docs.astral.sh/uv/) (instala o Python 3.12 se preciso)
- Git
- Um projeto no [Supabase](https://supabase.com)
- Node e n8n, só para a automação (testado com Node 24 e n8n 2.50.11)

### 1. Instalar e configurar

```bash
git clone https://github.com/diunkz/radar_expansao.git
cd radar_expansao
uv sync
cp .env.example .env        # Mac e Linux
copy .env.example .env      # Windows
```

No `.env`, preencha `DATABASE_URL` com a conexão **Session pooler** do Supabase (menu **Connect**). Nunca versione esse arquivo.

### 2. Criar o banco e carregar os dados

```bash
uv run python src/transformacao/aplicar_sql.py sql/00_bronze.sql
uv run python src/transformacao/aplicar_sql.py sql/01_silver.sql
uv run python src/transformacao/aplicar_sql.py sql/02_gold.sql
uv run python src/transformacao/aplicar_sql.py sql/03_acesso.sql
uv run python src/ingestao/ingerir.py
uv run python src/transformacao/aplicar_sql.py --query "select silver.atualizar(); select gold.atualizar(); select gold.validar();"
```

### 3. Abrir o dashboard

O app usa o usuário `radar_leitura`. Defina uma senha para ele no **SQL Editor** do Supabase, usando só letras e números:

```sql
alter role radar_leitura password '<senha forte>';
```

Crie o arquivo `.streamlit/secrets.toml` (fora do Git) com a conexão desse usuário. É a mesma do `.env`, trocando o usuário `postgres.<projeto>` por `radar_leitura.<projeto>` e a senha:

```toml
DATABASE_URL = "postgresql://radar_leitura.<projeto>:<senha>@<host do pooler>:5432/postgres"
```

```bash
uv run streamlit run src/app/app.py
```

Na primeira execução, o Streamlit pode pedir um e-mail no terminal. É opcional: aperte **Enter** para continuar.

### 4. Testes

```bash
uv run pytest
```

Rode depois da carga. Os testes de silver e gold usam o banco do `.env` e desfazem tudo ao final; não rode junto com a automação.

### 5. Automação com n8n

Inicie o n8n **a partir da pasta do projeto**:

```bash
# Mac e Linux
N8N_LISTEN_ADDRESS=127.0.0.1 NODES_EXCLUDE="[]" n8n start
```

```powershell
# Windows (PowerShell)
$env:N8N_LISTEN_ADDRESS="127.0.0.1"; $env:NODES_EXCLUDE="[]"; n8n start
```

Abra `http://127.0.0.1:5678`, importe [n8n/radar_expansao.json](n8n/radar_expansao.json) e publique o workflow. O agendamento só roda com o computador ligado e o n8n aberto.

## Como eu usei IA neste projeto

Usei o **Claude Code** no VS Code, guiado por documentos que ficam no repositório: [prd.md](prd.md) (o quê), [spec.md](spec.md) (como), [agents.md](agents.md) (regras), [CONTEXTO.md](CONTEXTO.md) (memória) e [plan.md](plan.md) (etapas).

**Como foi o trabalho**
- Primeiro refinei os documentos com a IA, testando as APIs só com leitura, antes de escrever código.
- Depois executei uma etapa por vez: a IA escrevia o código, aplicava o SQL e rodava os critérios de aceite, e só avançava com a minha aprovação.
- As regras de negócio (faixa de 50 a 500 mil, pesos 40/30/30, anos de comparação e percentil) foram decisões do time.

**O que precisou de correção**
- O comando do workflow n8n proposto pela IA só funcionava em Mac e Linux; uma pergunta sobre Windows revelou a falha.
- Um teste da gold tinha a conta esperada errada; o SQL estava certo.
- O teste do dashboard passava o usuário só de leitura para os outros testes; a permissão do banco bloqueou as gravações e o teste foi isolado.
- O MCP do Supabase foi configurado, mas não chegou a ser validado; o SQL foi aplicado pelo `aplicar_sql.py`.

As escolhas feitas pela IA e ainda não revisadas pelo time estão marcadas em [CONTEXTO.md](CONTEXTO.md). Os prompts, o que a IA entregou e os ajustes estão em [prompts/](prompts/).

## Apresentação

[apresentacao/radar_expansao.pptx](apresentacao/radar_expansao.pptx) (abre no PowerPoint e pode ser importada no Google Slides).
