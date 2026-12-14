# Referência das APIs — testada na prática

> Todas as chamadas abaixo foram **executadas de verdade em 13/12/2026** (navegador, mesma origem da API).
> Use este arquivo como fonte única de códigos, parâmetros e pegadinhas. **Não invente códigos de agregado/variável/série: se precisar de outro, valide em `/metadados` e registre aqui.**

---

## 1. IBGE — Localidades (`/api/v1/localidades`)

| Uso | Endpoint | Observação |
|---|---|---|
| Regiões | `GET https://servicodados.ibge.gov.br/api/v1/localidades/regioes` | 5 regiões (id 1–5, siglas N, NE, SE, S, CO) |
| UFs | `GET .../api/v1/localidades/estados` | 27 UFs; cada UF traz a região |
| Municípios (aninhado) | `GET .../api/v1/localidades/municipios` | **5.571** municípios |
| **Municípios (achatado) ✅ recomendado** | `GET .../api/v1/localidades/municipios?view=nivelado` | Chaves planas: `municipio-id`, `municipio-nome`, `UF-id`, `UF-sigla`, `UF-nome`, `regiao-id`, `regiao-sigla`, `regiao-nome`, `regiao-imediata-*`, `regiao-intermediaria-*`, `microrregiao-*`, `mesorregiao-*` |

### ⚠️ Pegadinha real nº 1 — município novo quebra parser ingênuo
- **Boa Esperança do Norte (MT), código `5101837`**, aparece na API de localidades com **`microrregiao: null`** (e, no modo nivelado, `microrregiao-id` e `mesorregiao-id` nulos).
- Código que faz `m["microrregiao"]["mesorregiao"]["UF"]["sigla"]` **quebra** (`TypeError`).
- ✅ Solução: usar `?view=nivelado` (traz `UF-sigla` e `regiao-*` preenchidos) **ou** navegar por `regiao-imediata → regiao-intermediaria → UF`.

---

## 2. IBGE — Agregados (`/api/v3/agregados`)

### Padrão de chamada
```
GET https://servicodados.ibge.gov.br/api/v3/agregados/{agregado}/periodos/{periodos}/variaveis/{variaveis}?localidades={nivel}[{ids}]&classificacao={cls}[{cats}]
```
- `periodos`: um (`2025`), vários separados por `|` (`2019|2020|2021`), ou `all` (**não use com N6[all]**).
- `variaveis`: uma ou várias separadas por `|` (`63|2265`).
- `localidades`:
  - `N1[all]` = Brasil · `N2[all]` = Grandes Regiões · `N3[all]` = UFs · `N6[all]` = todos os municípios
  - `N6[N3[31]]` = municípios da UF 31 (MG) · `N6[3550308]` = um município
- `classificacao`: obrigatória quando a tabela tem classificações e você quer categorias específicas (ex.: idade).
- Metadados (sempre que tiver dúvida): `GET .../api/v3/agregados/{agregado}/metadados`
- Períodos disponíveis: `GET .../api/v3/agregados/{agregado}/periodos` → **usar no incremental**.

### Formato da resposta (sempre igual)
```json
[ { "id": "9324", "variavel": "População residente estimada", "unidade": "Pessoas",
    "resultados": [ { "classificacoes": [ ... ],
        "series": [ { "localidade": { "id": "1100015", "nivel": {"id":"N6","nome":"Município"}, "nome": "Alta Floresta D'Oeste - RO" },
                      "serie": { "2025": "22787", "2026": "22724" } } ] } ] } ]
```
- Lista de **variáveis** → cada uma com lista de **resultados** (1 por combinação de categorias) → cada resultado com lista de **séries** (1 por localidade) → `serie` é um **dicionário período→valor**.
- **Todos os valores vêm como texto** (`"22787"`, `"0.14"`). O nome do município já vem com ` - UF` no fim.

### Indicadores do projeto (obrigatórios ✅ e extras para Farmácia ➕)

| | Indicador | Agregado | Variável | Classificação | Períodos disponíveis (13/12/2026) | Nível |
|---|---|---|---|---|---|---|
| ✅ | População residente estimada | **6579** | **9324** (Pessoas) | — | 2001–2006, 2008, 2009, 2011–2021, **2024, 2025, 2026** | N1, N2, N3, N6 |
| ✅ | PIB a preços correntes | **5938** | **37** (**Mil Reais**) | — | **2002–2023** (2024 ainda não publicado) | N1, N2, N3, N6 (+N8, N9) |
| ✅ | IPCA – variação mensal | **7060** | **63** (%) | `315[7169]` Índice geral (padrão) | **202001 → 202611** | N1, N6, N7 |
| ➕ | IPCA – acumulado 12 meses | 7060 | **2265** (%) | `315[7169]` | idem | N1 |
| ➕ | IPCA – Produtos farmacêuticos (mensal e 12m) | 7060 | 63 \| 2265 | **`315[7662]`** "6101.Produtos farmacêuticos" | idem | N1 |
| ➕ | População residente, **área e densidade** – Censo 2022 (usada no projeto desde a v1.1) | **4714** | **93** (Pessoas) · **6318** (Área, km²) · **614** (Densidade, hab/km²) | — | 2022 | N1, N2, N3, N6 |
| (alternativa) | População residente – Censo 2022 (só população) | 4709 | 93 (Pessoas) | — | 2022 | N1, N2, N3, N6 |
| ➕ | População por idade – Censo 2022 (para % 60+) | **9514** | **93** (Pessoas) | `2[6794]` Sexo=Total · `286[113635]` Forma decl.=Total · `287[...]` Idade (abaixo) | 2022 | N1, N2, N3, N6 |
| ➕ | Renda domiciliar mensal por pessoa, média – Censo 2022 (critério Poder de compra desde a v1.3) | **10295** | **13431** (Reais) · mediana: 13534 (não usada) | `2[6794]` Sexo=Total · `86[95251]` Cor=Total · `58[95253]` Idade=Total | 2022 | N1, N2, N3, N6 |
| (não usada) | PIB por setor: valor adicionado total, indústria, serviços privados, administração pública, agro | 5938 | 498 · 517 · 6575 · 525 · 513 (Mil Reais) | — | **até 2021**: 2022 e 2023 vêm como `...` | N1, N2, N3, N6 |
| ➕ (opcional) | Índice de envelhecimento / Idade mediana – Censo 2022 | **9515** | **10612** / **10613** | — | 2022 | N1, N2, N3, N6 |

Outras categorias úteis da classificação 315 do IPCA: `7660` = "6.Saúde e cuidados pessoais", `7661` = "61.Produtos farmacêuticos e óticos". Variáveis do 7060: `63` mensal, `69` acumulada no ano, `2265` acumulada 12 meses, `66` peso mensal.

**Categorias de idade (classificação 287 da tabela 9514) — validadas:**
| Categoria | id |
|---|---|
| Total | `100362` |
| 60 a 64 anos | `93095` |
| 65 a 69 anos | `93096` |
| 70 a 74 anos | `93097` |
| 75 a 79 anos | `93098` |
| 80 a 84 anos | `49108` |
| 85 a 89 anos | `49109` |
| 90 a 94 anos | `60040` |
| 95 a 99 anos | `60041` |
| 100 anos ou mais | `6653` |
(Demais faixas de 5 anos: 0–4 `93070`, 5–9 `93084`, 10–14 `93085`, 15–19 `93086`, 20–24 `93087`, 25–29 `93088`, 30–34 `93089`, 35–39 `93090`, 40–44 `93091`, 45–49 `93092`, 50–54 `93093`, 55–59 `93094`.)

### Chamadas prontas (copiar e colar)
```text
# População estimada — 1 período, todos os municípios (≈680 KB, 5.571 séries, < 1 s)
https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/2026/variaveis/9324?localidades=N6[all]

# PIB municipal — 1 período, todos os municípios (≈690 KB, 5.570 séries)
https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/2023/variaveis/37?localidades=N6[all]

# Censo 2022 — população, área e densidade (≈2 MB, ≈14 s; testado pelo squad em 13/12/2026)
https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93|6318|614?localidades=N6[all]

# Censo 2022 — população por idade (60+) de uma UF (ex.: SP=35). Fazer 1 chamada por UF.
https://servicodados.ibge.gov.br/api/v3/agregados/9514/periodos/2022/variaveis/93?localidades=N6[N3[35]]&classificacao=2[6794]|286[113635]|287[100362,93095,93096,93097,93098,49108,49109,60040,60041,6653]

# Censo 2022 — renda domiciliar mensal por pessoa, média (5.570 séries, todas com valor)
https://servicodados.ibge.gov.br/api/v3/agregados/10295/periodos/2022/variaveis/13431?localidades=N6[all]&classificacao=2[6794]|86[95251]|58[95253]

# Regiões metropolitanas e seus municípios (90 regiões, ≈92 KB)
https://servicodados.ibge.gov.br/api/v1/localidades/regioes-metropolitanas

# IPCA geral + Produtos farmacêuticos, mensal + 12m, um mês
https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202611/variaveis/63|2265?localidades=N1[all]&classificacao=315[7169,7662]

# Períodos disponíveis (usar no incremental)
https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos
https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos
https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos
```

### ⚠️ Pegadinhas reais do IBGE (testadas)

| # | Pegadinha | Evidência (13/12/2026) | Como tratar |
|---|---|---|---|
| 2 | **Limite de volume** derruba a chamada | `6579/periodos/all/...?localidades=N6[all]` → **HTTP 500 `{"statusCode":500,"message":"Internal server error"}`** (≈22 períodos × 5.571 ≈ 122 mil valores). Já 5 anos de PIB × N6[all] (≈28 mil valores) → 200 OK, ≈1 MB | **1 chamada por período** com `N6[all]`; se falhar, **fallback por UF** (`N6[N3[uf]]`). Observação: o erro **não diz** que é limite — é um 500 genérico |
| 3 | Estimativa de população **não existe em todos os anos** | Faltam **2007, 2010, 2022, 2023** | Ler `/periodos` antes de pedir; 2022 vem do **Censo** (tabela 4714) |
| 4 | **Quebra metodológica** nas estimativas | Estimativas até 2021 são projeções sobre a base do Censo 2010; a partir de 2024 a base é o Censo 2022 | Crescimento recente = **Censo 2022 → estimativa mais recente** (mesma base). Evitar 2021→2026 |
| 5 | **PIB atrasado** em relação à população | PIB mais recente = **2023**; população mais recente = **2026** | PIB per capita usa população do **mesmo ano do PIB** (ver regra no `spec.md`). Atenção: o PIB 2024 pode sair a qualquer momento (o IBGE costuma publicar em dezembro) → ótimo teste para o incremental do n8n |
| 6 | **5.571 × 5.570** municípios | População 2025/2026 e localidades: 5.571 (inclui Boa Esperança do Norte–MT, 5101837). PIB 2023: 5.570 | O município novo fica **sem PIB 2023 e sem Censo 2022** → inelegível por "dados insuficientes"; mantido nas dimensões |
| 7 | **Valores especiais em texto** | `"..."` encontrado em 11 municípios em 2001 (ex.: Mojuí dos Campos–PA, Aroeiras do Itaim–PI, Nazária–PI — municípios que ainda não existiam) e no município novo em 2021/2024 | Regra geral: **qualquer valor que não case com `^-?\d+(\.\d+)?$` vira NULL** (cobre `-`, `...`, `..`, `X`). **Exceção:** `-` na 9514 é zero (nº 7b) |
| 7b | **`-` na 9514 é zero**, não dado ausente | SP, Censo 2022: 219 valores `-` nas 9 faixas 60+ (206 em "100 anos ou mais", 12 em "95 a 99", 1 em "90 a 94"). Nos 645 municípios, a soma de todas as faixas de idade com `-` = 0 é igual ao Total publicado (só SP foi testado; `notebooks/01_exploracao_apis.ipynb` §3.4) | Na 9514, `-` → **0**; nas demais tabelas, `-` → NULL (`spec.md` §5.3, S3). `...` (não disponível) e `X` (omitido para não identificar o informante) continuam NULL |
| 8 | Tudo vem como **texto** | `"0.14"`, `"22787"` | Cast para `numeric` só na silver |
| 9 | PIB em **mil reais** | Variável 37, unidade "Mil Reais" | PIB per capita em R$ = `pib_mil_reais * 1000 / populacao` |
| 9b | **PIB per capita não é renda** | Maricá-RJ: PIB de R$ 656 mil por pessoa ao ano (2023) e renda de R$ 1.708 por pessoa ao mês (Censo 2022) | Renda = tabela 10295; PIB só no alerta, no aviso "PIB atípico" e na P5 |
| 9c | **PIB por setor parou em 2021** | 5938, variáveis 498, 517, 525, 513 e 6575: HTTP 200, mas todos os 5.570 valores de 2022 e 2023 são `...` | Não usar para o ano mais recente; HTTP 200 não garante que há dado |
| 9d | **Regiões metropolitanas repetem município** e se sobrepõem | Na de São Paulo (`04901`), a capital aparece 5 vezes (43 itens, 39 municípios); 39 municípios do país estão em 2 regiões | `distinct` por município; guardar uma lista de regiões, não uma só |
| 10 | IPCA sem `classificacao` | Retorna o **Índice geral (7169)** por padrão | Sempre explicitar `classificacao=315[7169,7662]` para ficar auditável |
| 11 | IPCA da tabela 7060 **começa em 2020-01** | Períodos 202001 → 202611 | Histórico macro do projeto começa em **jan/2020** (alinhar Selic e câmbio) |

---

## 3. Banco Central — SGS (`api.bcb.gov.br`)

### Padrão de chamada
```
GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa
GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados/ultimos/{N}?formato=json     # últimos N valores (ótimo para checar novidade)
```
Resposta: `[{"data":"11/12/2026","valor":"5.7401"}, ...]` → **data `dd/MM/aaaa` e valor em texto com ponto decimal**.

| | Série | Código | Periodicidade observada | Leitura em 13/12/2026 |
|---|---|---|---|---|
| ✅ | Meta da Selic (% a.a.) | **432** | **Diária em dias corridos**, incluindo **datas futuras** até a próxima reunião do Copom | 13,75% (vigente desde 17/09/2026; série já traz valores até **27/01/2027**) |
| ✅ | Câmbio dólar — **compra** (R$/US$) | **10813** | Diária, **só dias úteis** | 5,7401 em 11/12/2026 |
| (referência) | Câmbio dólar — venda | 1 | Diária, dias úteis | 5,7407 em 11/12/2026 → confirma que **10813 é a cotação de compra** (sempre um pouco abaixo da venda) |

### ⚠️ Pegadinhas reais do BCB (testadas)

| # | Pegadinha | Evidência | Como tratar |
|---|---|---|---|
| 12 | **Sem datas → erro** | `.../sgs.432/dados?formato=json` → **HTTP 406** "O sistema aceita uma janela de consulta de, no máximo, 10 anos em séries de periodicidade diária" | Sempre enviar `dataInicial` e `dataFinal` |
| 13 | **Janela > 10 anos → erro** | 01/01/2015–31/12/2025 → **HTTP 406** (mesma mensagem). 01/01/2016–31/12/2025 → 200 OK (≈98 KB para a 10813) | **1 chamada por ano-calendário** (simples, auditável, muito abaixo do limite) |
| 14 | **Selic com datas futuras** | Consulta 01/11/2026–31/01/2027 retornou 88 linhas, a última em **27/01/2027** | Bronze guarda como veio; **silver filtra até hoje, na data de São Paulo** (`spec.md` §5.3, S8) |
| 15 | Selic é **dias corridos**; câmbio é **dias úteis** | 432 tem fins de semana; 10813 não | Agregação mensal: Selic = **valor do último dia do mês (≤ hoje)**; câmbio = **média do mês** e **último dia útil** |
| 16 | Erros vêm com HTTP **406** e JSON `{"error": ..., "message": ...}` | — | `try/except` + checar `status_code`; não gravar erro na bronze (vai para `bronze.log_execucao`) |
| 17 | **Janela sem dados → HTTP 404**, não lista vazia | 10813 de 12 a 13/12/2026 (fim de semana) → **404** `Value(s) not found`. Série inexistente também é 404, mas com `A serie nao existe!` | Olhar o texto do erro: o primeiro é aviso só para o dólar em janeiro; o resto é erro (`spec.md` §3.2) |
| 18 | Data final **no futuro é aceita** | 432 e 10813 até 31/12/2026 → 200 OK | Pedir sempre o ano inteiro: a URL não muda de um dia para o outro, e só entra versão nova se houver cotação nova |

### Foto do cenário em 13/12/2026 (só para contexto do PRD — o app calcula sozinho)
- **Selic meta**: 15,00% em 13/12/2025 → cortes em 19/03 (14,75), 30/04 (14,50), 18/06 (14,25), 06/08 (14,00) e 17/09/2026 (**13,75%**). Δ12m = **−1,25 p.p.**
- **Dólar (compra, 10813)**: 5,5018 em 31/12/2025 → **5,7401** em 11/12/2026.
- **IPCA nov/2026**: 0,36% no mês; **4,82% em 12 meses**.
- **IPCA Produtos farmacêuticos nov/2026**: −0,16% no mês; **3,34% em 12 meses**.

---

## 4. Plano de chamadas (backfill) — 98 respostas em 13/12/2026 (+1 por período novo) e 6 consultas a `/periodos`

| Bloco | Chamadas | Lote | Volume aprox. |
|---|---|---|---|
| Localidades (regiões, UFs, municípios nivelado, regiões metropolitanas) | 4 | — | < 2 MB |
| 6579 população estimada | 22 | 1 por período, `N6[all]` | ≈ 15 MB |
| 5938 PIB | 22 | 1 por período, `N6[all]` | ≈ 15 MB |
| 4714 Censo 2022 (população, área, densidade) | 1 | `N6[all]` | ≈ 2 MB |
| 9514 Censo 2022 por idade | 27 | 1 por UF | ≈ 5 MB |
| 10295 Censo 2022, renda por pessoa | 1 | `N6[all]` | ≈ 1 MB |
| 7060 IPCA geral + farma (63 \| 2265) | 7 | 1 por ano (2020–2026) | < 1 MB |
| BCB 432 e 10813 | 14 | 1 por ano-calendário (2020–2026), cada série | < 1 MB |

Boas práticas de chamada: `timeout=60`, até 3 tentativas com espera exponencial (ex.: `tenacity`), pausa de ~0,5 s entre chamadas, header `User-Agent: radar-expansao/1.0 (projeto acadêmico)`.

---

## 5. Lacunas conhecidas (fora do escopo, viram "próximos passos")
- **Concorrência** (número de farmácias por município) não existe nas duas APIs → fontes futuras: CNPJ da Receita (CNAE 4771-7/01), cadastros da ANVISA/CNES.
- **Renda das famílias mais nova que 2022** por município: no IBGE, só o Censo mede.
- **Cobertura de planos de saúde** por município (ANS dados abertos) — bom preditor para farmácia, fora das duas fontes obrigatórias.
