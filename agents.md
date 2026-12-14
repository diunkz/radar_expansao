# AGENTS — Regras de desenvolvimento com IA

**Projeto:** Radar de Expansão — rede de farmácias | São Paulo  
**Versão:** 1.3 | **Data:** 14/12/2026

## 1. Contexto obrigatório

Antes de propor código, ler integralmente `prd.md` e `spec.md`, verificar o estado dos arquivos existentes e seguir a fonte única de parâmetros planejada em `config/parametros.py`. **Não tratar hipóteses de planejamento como integrações testadas.** Durante a Etapa 1, apenas documentos; exploração das APIs será na Etapa 2. Trabalhar em tarefas pequenas, com validação e commit por entrega funcional. Preservar as decisões aprovadas pelo time, inclusive crescimento Censo 2022 → estimativa e alerta de PIB industrial.

## 2. Estrutura do repositório

- `src/ingestao/`: clientes IBGE/BCB, processamento por lotes, persistência de `bronze.api_respostas` e `bronze.controle_execucao`.
- `src/transformacao/`: transformação Silver/Gold, modelos, chaves de deduplicação e validações.
- `src/app/`: interface Streamlit, somente leitura da Gold; cálculo interativo de pesos apenas com notas já presentes na Gold.
- `config/parametros.py`: **fonte única** dos pesos, faixa populacional, `LIMIAR_VA_INDUSTRIA`, janela macro, `TAMANHO_LOTE_IBGE`, `TIMEOUT_REQUISICAO_S`, `MAX_TENTATIVAS`, `JANELA_RECAPTURA` e `FORCAR_RECALCULO`; arquivo previsto, não implementado na Etapa 1.
- `n8n/`: workflow JSON exportado, instruções e evidência de execução.
- `prompts/`: prompts, entregas da IA, revisão humana e correções, inclusive desta v1.2.
- raiz: documentação, `requirements.txt`, `.gitignore`, `.env.example`.

O arquivo `drop_bronze.py` é **expressamente proibido** neste repositório.

## 3. Convenções

- Python: `snake_case` para arquivos, funções e variáveis; `UPPER_SNAKE_CASE` para constantes; tipagem e docstrings em funções não triviais.
- Banco: schemas `bronze`, `silver`, `gold`; tabelas/colunas em `snake_case`, todos os nomes iguais aos contratos em `spec.md`.
- Datas: `DATE` no banco; ingestão `TIMESTAMPTZ` em UTC; mês corrente não entra nas agregações macro de **36 meses completos**.
- Identificadores IBGE: **texto desde a leitura** (`dtype=str` quando aplicável), nunca `float`; valores monetários `NUMERIC`.
- Notas: **somente** `nota_populacao`, `nota_crescimento`, `nota_pib_habitante`, `nota_final`; parcelas `contrib_populacao`, `contrib_crescimento`, `contrib_pib_habitante`; nomes `score_*` proibidos.
- Rastreabilidade: fatos Silver com `bronze_id`, respostas com `run_id` ligado a `bronze.controle_execucao`, `hash_payload` calculado de JSON canônico (chaves ordenadas, sem espaços supérfluos).
- Parâmetros: não duplicar pesos, faixa populacional, janela macro, `LIMIAR_VA_INDUSTRIA`, `TAMANHO_LOTE_IBGE`, `TIMEOUT_REQUISICAO_S`, `MAX_TENTATIVAS`, `JANELA_RECAPTURA` ou `FORCAR_RECALCULO` fora de `config/parametros.py`; Gold registra valores aplicados para auditoria. Os pesos base são declarados no `prd.md`.
- SQL com parâmetros vinculados; nunca interpolar entradas de usuário em comandos.

## 4. O que a IA deve fazer sempre

1. Dizer qual **etapa e objetivo** será executado, arquivos afetados e como validar.
2. Conferir `prd.md` e `spec.md` antes de implementar; apontar incoerências e pendências sem decidir pelo time.
3. Fazer somente mudanças da tarefa, preservando trabalho de outros colaboradores.
4. Ao depender de informação de API não testada, usar exatamente **[A CONFIRMAR — Etapa 2]**, registrar em decisões pendentes e **não inventar** agregados, variáveis, anos, limites, unidades ou resultados. Quando a informação **já tiver sido testada** (nesta ou em outra branch do time), marcar com ✅ e citar a evidência: branch, arquivo, commit e data do teste.
5. Reaproveitar da Fase 1 a organização de `main.py`, `carga_bronze.py`, `carga_silver.py`, `carga_gold.py`, `correcao_texto.py`, `test_silver.py`, `test_gold.py`, `CHAVES_POR_TABELA` e `CONVERSAO_TIPOS`, aplicando as mudanças documentadas na SPEC.
6. Persistir cada resposta da API na Bronze assim que recebida, por lotes; preferir inserção em lote a operação linha a linha e nunca juntar todas as respostas em memória.
7. Silver: usar `UPSERT (INSERT ... ON CONFLICT)` com chaves de `CHAVES_POR_TABELA`, sem recriar as tabelas a cada execução.
8. Atualizar Silver e Gold somente quando `bronze.controle_execucao.respostas_novas > 0` ou em execução manual com `FORCAR_RECALCULO` ativo; na Gold, recomputar o conjunto de rankings em **uma transação** por `DELETE + INSERT`, com `ROLLBACK` em caso de erro; preservar permissões, views e leitura do Streamlit.
9. Manter `nome_municipio` com acentos e `nome_normalizado` (maiúsculas, sem acentos) para busca/junção; preservar população Censo 2022 separada de estimativas, sem comparar estimativas que atravessem a mudança de base.
10. Testar pesos, notas, contribuições, elegibilidade, top 10 reprodutível, correlação Spearman, controle de execução, contexto macro fechado e indicadores ausentes conforme SPEC.
11. Documentar toda mudança de API, esquema, cálculo ou infraestrutura no PRD/SPEC **no mesmo commit**, com log de validações executadas e limitações reais.
12. Registrar em `prompts/` prompt, entrega, revisão humana; propor commits pequenos com Conventional Commits e solicitar revisão da equipe para alterações estruturais.

## 5. O que a IA nunca deve fazer

- **Criar, portar ou executar `drop_bronze.py`**; excluir, truncar ou modificar irreversivelmente a Bronze e seu histórico.
- Fazer `DROP TABLE` para atualização da Gold ou Silver em execuções incrementais; na Gold utilizar a estratégia transacional definida na SPEC.
- Inserir senha, token, `.env`, string real de conexão ou segredo em código, logs, prompts ou GitHub.
- Inventar respostas de API, períodos, identificadores de variáveis, unidades, contagens de municípios, resultados de teste ou commits.
- Marcar tarefa concluída sem evidência correspondente, afirmar commit/push não executado ou simular execução n8n.
- Introduzir `score_*` ou nomes de colunas divergentes da SPEC, ou duplicar parâmetros que devem ficar na fonte única.
- Alterar pesos, elegibilidade, cenário de exclusão industrial ou precedência entre fontes populacionais sem decisão expressa do time e atualização de documentos.
- Fazer `git push --force`, reescrever histórico ou sobrescrever trabalho de outras branches sem alinhamento.
- Exibir proxy de PIB/habitante como PIB per capita oficial ou interpretar alerta industrial indeterminado como falso.
- Atribuir causalidade ou incluir concorrência/demanda farmacêutica como se fossem medidas pelos dados IBGE/BCB.

## 6. Git e revisão

Usar branches curtas como `docs/etapa-01-prd`, `docs/etapa-01-spec`, `docs/etapa-01-agents` ou branches compartilhadas acordadas pelo time; abrir PR para integrar na `main` quando aplicável. Antes de criar a branch, sincronizar com a `main` para evitar divergência. Commits em padrão **Conventional Commits**:

- `docs: define requisitos para rede de farmacias`
- `docs: especifica arquitetura e modelos bronze silver gold`
- `docs: estabelece regras de uso de IA e registra prompts`
- `feat: implementa ingestao do IBGE`
- `fix: corrige tratamento de valores ausentes`
- `test: valida idempotencia da carga silver`

Commits devem refletir **arquivos efetivamente modificados** e conter testes/validação pertinentes; evitar `projeto final` e arquivos que misturam várias etapas.

## 7. Segurança e colaboração

- Usar `.env` local e mecanismos seguros de credenciais em produção (GitHub Secrets e n8n).
- Nunca compartilhar segredos em prompts; anonimizar quaisquer exemplos sensíveis.
- Respeitar o recorte paulista, a vertical farmácias e os critérios aprovados no PRD.
- Não alterar o banco de produção durante a fase exclusiva de planejamento.
- Solicitar revisão por integrante do time antes da integração na `main` quando possível.
- Manter Bronze histórica e operação auditável por `run_id`; execuções sem novidades devem ser registradas como comportamento esperado, não como falha.

## 8. Definição de pronto por tarefa

Objetivo implementado, requisitos e pendências revisados, evidência real de validação, documentação sincronizada, prompt registrado (quando IA participou) e mensagem de commit descritiva. A Etapa 1 termina com `prd.md`, `spec.md`, `agents.md`, histórico em `prompts/` e versionamento no repositório — **não exige** banco populado, APIs testadas nem dashboard em produção. Na Etapa 5, os testes devem incluir soma dos pesos = 1, notas em [0,100], contribuições somando `nota_final`, top 10, notas e posições invariáveis em duas execuções seguidas com `FORCAR_RECALCULO` ativo e sem dados novos, exclusão de municípios fora da faixa, crescimento exclusivamente Censo 2022 → estimativa e correlações de Spearman documentadas.

## Histórico de alterações

- **v1.1 — 14/12/2026:** reforça regras da Bronze histórica, controle e hash, reaproveitamento seguro da Fase 1, `UPSERT` Silver, Gold transacional, fonte única de parâmetros, nomes `nota_*`, calendário, fontes pendentes e validação do ranking. (D1–D11; Incoerências 1–4)
- **v1.2 — 14/12/2026:** consolida parâmetros de rede, recaptura e recálculo na fonte única; fixa o gatilho de atualização Silver/Gold e o teste de reprodutibilidade forçada. (A3–A4)
- **v1.3 — 14/12/2026:** permite incorporar resultados de API já testados em outra branch do time, desde que marcados com ✅ e com a evidência citada (branch, arquivo, commit e data).
