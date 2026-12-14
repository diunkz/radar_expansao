# Direção de design do app — "Radar Vitalis"

> Objetivo: um diretor sem formação em dados abre o link e, em **30 segundos**, sabe **onde abrir** e **se é hora**. O efeito "uau" vem de **clareza + acabamento**, não de enfeite. Tudo com componentes nativos do Streamlit (≥ 1.46, por `st.badge`, `st.segmented_control` e as opções novas de tema) + Plotly (nada de CSS pesado que quebra no deploy).

## 1. Princípios
1. **O título é a resposta.** Cada página abre com uma frase que já responde a pergunta (ex.: *"Comece por <Cidade 1>, <Cidade 2> e <Cidade 3>. Momento: Neutro."*, gerada da gold). Gráfico vem depois, como prova.
2. **Uma decisão por tela.** Ranking = onde; Cenário = quando; Simulador = e se; Município = por quê; Como calculamos = confiança.
3. **Língua do dinheiro** (PN-12): "cresce 2,1% ao ano", não "CAGR 0,021". Números em pt-BR (`1.234,5`), com unidade e data de referência.
4. **Cor nunca sozinha:** todo status tem cor **+ ícone + texto** (acessibilidade e impressão em P&B no pitch).
5. **Sempre mostrar a fonte:** rodapé fixo "IBGE (estimativa 2026, PIB 2023) · BCB até dd/mm · atualizado em dd/mm hh:mm · banco: oficial".

## 2. Identidade
| Token | Valor | Uso |
|---|---|---|
| Primária | `#0F766E` (verde-petróleo, farmácia) | Botões, destaques, barras de nota |
| Texto | `#0F172A` | Corpo |
| Fundo / cartões | `#F6F8F7` / `#FFFFFF` | Página / containers com borda |
| Borda | `#E2E8F0` | Containers, tabelas |
| 🟢 Favorável / verde | `#15803D` | Sinal verde, Top 5 |
| 🟡 Neutro / amarelo | `#B45309` (âmbar escuro, legível em fundo branco) | Sinal amarelo |
| 🔴 Cautela / vermelho | `#B91C1C` | Sinal vermelho, ⚠️ diluição |
| Neutro de gráfico | `#94A3B8` | Cidades fora do destaque |
| Fonte | **Inter** (corpo e títulos), cantos `medium` | Tema em `.streamlit/config.toml` |

Regra de gráfico: **cinza para o contexto, cor para o que importa** (ex.: Top 10 em cinza, Top 5 em verde-petróleo, cidade selecionada em destaque).

## 3. Estrutura (st.navigation, layout `wide`, ícones Material)
| Página | Ícone | Bloco "uau" | Componentes |
|---|---|---|---|
| **Ranking** (início) | `:material/radar:` | **Cartões do Top 5 recomendado** (1 por região imediata): ordem grande, posição no ranking, cidade/UF, nota, 2 "chips" de por quê (`st.badge` ou texto com ícone) e ⚠️ −10% se houver diluição | Faixa do semáforo (4 pílulas + leitura) · `st.metric` ×4 · cartões Top 5 (`st.container(border=True)` em `st.columns(5)`) · `st.dataframe` com `column_config.ProgressColumn` nas 5 notas e coluna de alerta · filtros na sidebar (Região, UF, faixa) |
| **Município** | `:material/location_city:` | **Gráfico radar (Scatterpolar) das 5 notas** da cidade × mediana dos elegíveis: o "radar" do nome | Seletor com busca · cartões população, densidade, renda das famílias, PIB per capita (vs. média da UF) · "Cresce em gente × cresce em economia" (2 barras lado a lado, vermelho se diluindo) · posição nacional/UF · motivo se inelegível |
| **Simulador** | `:material/tune:` | **Slope chart**: posição no perfil oficial × no perfil escolhido, linhas coloridas para quem entra/sai do Top 10 | Botões segmentados (`st.segmented_control`) Proximidade / Pesos iguais / Premium · sliders · `st.toggle` "Aplicar penalidade de diluição" · chips "Entraram" / "Saíram" |
| **Cenário** | `:material/monitoring:` | **Semáforo grande** com os 4 sinais e a frase-recomendação (em Cautela: "segurar o caixa") | 3 gráficos de linha pequenos (Selic, dólar, IPCA geral × farma) com o último valor anotado e a **faixa da meta** de inflação sombreada |
| **Como calculamos** | `:material/menu_book:` | **Fluxo visual** fonte → bronze → silver → gold → app (`st.graphviz_chart`) | Critérios e pesos (da gold), penalidade, filtros, limitações, robustez, 1–2 citações do Datacast (só de `datacast_citacoes.md`) |

## 4. Microcopy (exemplos)
- Semáforo Cautela: **"Momento de cautela: juros e custos pesam. A recomendação é segurar o caixa (no máximo 1 loja no total, contando as já abertas, ou nenhuma) e usar esta lista como fila de prioridade quando o cenário virar."**
- Ritmo (nos cartões, do `lojas_recomendadas_agora`): **"Abrir agora"** nas primeiras da lista e **"Depois da reavaliação"** nas outras. No 1º mês Favorável (`leitura_mes_anterior` diferente de Favorável), as outras dizem **"Se a próxima leitura confirmar"**. Junto dos cartões: **"O número conta as lojas já abertas do plano de 2027."**
- Por quê: **"Cresce 2,1% ao ano (nota 96) e tem 1.850 hab./km² (nota 91)."**
- Diluição: **"⚠️ População +1,8% a.a., economia +0,6% a.a. real: a economia por habitante está encolhendo. Nota −10%."**
- PIB atípico (ℹ️, cinza, nunca vermelho: é aviso sobre o dado, não defeito da cidade): **"PIB atípico: o PIB por habitante passa de 3 vezes o da cidade típica do estado, o que pode vir de poucas atividades grandes. O alerta de diluição é pouco confiável aqui; confira antes de decidir."**
- Cidade pulada na recomendação (na tabela, ℹ️ cinza): **"Mesma região de Balneário Camboriú, que já está na recomendação."**
- Região do cliente (município inelegível): **"Fora do ranking: a Vitalis já atua nesta região."**
- Vazio: **"Nenhuma cidade com esses filtros. Tente ampliar a faixa de população."**
- Erro de banco: **"Não conseguimos ler os dados agora. Tente em 1 minuto."** (detalhe técnico só no log).

## 5. Qualidade (checklist do revisor `designer-ux-dataviz`)
- [ ] Teste dos 30 s passa com alguém de fora.
- [ ] Toda tela abre em < 3 s com cache (`@st.cache_data(ttl=3600)`); spinner com texto durante a carga.
- [ ] Nada de jargão técnico nas telas principais; termos técnicos só em "Como calculamos".
- [ ] Cores com contraste AA; status com ícone + texto.
- [ ] Gráficos: título-mensagem, eixos com unidade, sem legenda desnecessária, `hovertemplate` em pt-BR, `config={"displayModeBar": False}`.
- [ ] Funciona em tela de notebook (1366 px) e no celular (colunas empilham).
- [ ] Rodapé com fonte, data de referência e alvo do banco.

## 6. Fora do escopo (para não inflar)
Mapa coroplético (exige malhas do IBGE, ver PRD §6), login, CSS customizado extenso, animações, temas claro/escuro alternáveis.
