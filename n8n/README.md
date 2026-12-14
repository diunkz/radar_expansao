# n8n do Radar

O n8n busca o que há de novo no IBGE e no Banco Central e grava na bronze (`spec.md` §11). Aqui está como rodá-lo na sua máquina, com Docker, gravando só no banco **dev**. A partir do D5, o workflow final roda no n8n Cloud, e o Docker vira o plano B.

## 1. Subir o n8n

Com o Docker Desktop aberto, na raiz do repositório:

```bash
docker compose -f n8n/docker-compose.yml up -d
```

Abra http://localhost:5678 e crie o usuário dono. Ele fica só na sua máquina, e só ela acessa esse endereço.

| Para | Comando |
|---|---|
| Parar, sem perder nada | `docker compose -f n8n/docker-compose.yml stop` |
| Ligar de novo | `docker compose -f n8n/docker-compose.yml up -d` |
| Ver o que aconteceu | `docker compose -f n8n/docker-compose.yml logs --tail 50` |

Usuário, credencial e workflows ficam no volume `radar-n8n_dados_n8n`. Se ele for apagado, é preciso criar tudo de novo.

## 2. Criar a credencial "Supabase Radar"

No painel do Supabase, projeto de **dev**:
- **Connect > Session pooler:** host e usuário.
- **Database Settings > SSL Configuration:** baixe o certificado.

No n8n, crie uma credencial do tipo **Postgres** com o nome exato **Supabase Radar**:

| Campo | Valor |
|---|---|
| Host | o host do Session pooler |
| Database | `postgres` |
| User | `postgres.<código do projeto>` |
| Password | a senha do banco, digitada só aqui |
| Ignore SSL Issues | desligado |
| SSL | `Require` |
| CA Certificate | o conteúdo inteiro do certificado baixado |
| Port | `5432` |

Salve e confira se o teste de conexão passou. Sem o certificado, a conexão é recusada: o Supabase assina com uma autoridade própria.

| Banco | Como conectar |
|---|---|
| **dev** (hoje) | Com **Ignore SSL Issues** ligado e sem certificado. A conexão é cifrada, mas o n8n não confere com quem está falando. Aceito só aqui, para o teste |
| **oficial** | **Ignore SSL Issues** desligado e o certificado (CA) do Supabase colado, como na tabela acima. Ajustar na troca do D5 (`docs/AMBIENTES.md` §3) |

Host, usuário e senha nunca vão para o Git, nem em print.

## 3. Testar a gravação na bronze

O workflow `teste_gravacao_bronze.json` faz uma chamada ao IBGE (a inflação geral e a dos remédios de novembro de 2026) e grava a resposta na bronze.

1. No n8n, crie um workflow vazio e escolha **Import from File** no menu. Se ele já estiver na sua lista, pule este passo.
2. Em cada nó Postgres (são quatro), escolha a credencial **Supabase Radar**.
3. Clique em **Execute workflow** duas vezes e veja a saída do nó **Gravar na bronze**:

| Execução | `linhas_novas` |
|---|---|
| 1ª, num banco que ainda não tem essa resposta | 1 |
| 2ª em diante | 0 |

Cada execução abre e fecha um lote em `bronze.log_execucao`. Se a API falhar ou responder algo que não seja uma lista com dados, nada entra na bronze: o lote fecha como `erro`, com o motivo, e a execução fica vermelha.

Use só no **dev**: a linha gravada não pode ser apagada.
