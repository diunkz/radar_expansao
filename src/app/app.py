"""Dashboard do Radar de Expansão. Só lê a gold: nenhuma nota, posição ou sinal é calculado aqui."""

from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg
import streamlit as st
from psycopg.rows import dict_row

INDICADORES = {
    "selic_meta": ("Meta da Selic", "% ao ano", "p.p."),
    "ipca_12m": ("IPCA em 12 meses", "%", "p.p."),
    "cambio_usd": ("Dólar (média do mês)", "R$", "%"),
}
ICONES = {
    "favoravel": "🟢 favorável",
    "desfavoravel": "🔴 desfavorável",
    "estavel": "⚪ estável",
}
TODOS = "Todos"


@st.cache_data(ttl=3600, show_spinner="Carregando dados...")
def carregar_gold():
    with psycopg.connect(
        st.secrets["DATABASE_URL"],
        connect_timeout=15,
        sslmode="require",
        row_factory=dict_row,
    ) as conexao:
        consultas = {
            "ranking": "select * from gold.ranking_expansao order by posicao",
            "municipios": "select * from gold.indicadores_municipio order by municipio",
            "macro": "select * from gold.contexto_macro order by mes",
        }
        return {
            nome: [converter(linha) for linha in conexao.execute(consulta)]
            for nome, consulta in consultas.items()
        }


def converter(linha):
    return {k: float(v) if isinstance(v, Decimal) else v for k, v in linha.items()}


def formatar(valor, casas=0):
    if valor is None:
        return "sem dado"
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def abreviar_pib(mil_reais):
    """Só para exibição: a gold guarda o PIB em milhares de reais."""
    if mil_reais is None:
        return "sem dado"
    reais = mil_reais * 1000
    if reais >= 1e9:
        return f"{formatar(reais / 1e9, 1)} bi"
    return f"{formatar(reais / 1e6, 1)} mi"


def formatar_mes(mes):
    return mes.strftime("%m/%Y")


def exibir(campo, valor):
    """Só para exibição: reais sem casas decimais."""
    return (
        round(valor)
        if campo.startswith("pib_per_capita") and valor is not None
        else valor
    )


def mostrar_tabela(linhas, colunas):
    """colunas: {campo: (título, formato do Streamlit ou None)}."""
    if not linhas:
        st.info("Nenhum município para este filtro.")
        return
    st.dataframe(
        [{campo: exibir(campo, linha[campo]) for campo in colunas} for linha in linhas],
        hide_index=True,
        column_config={
            campo: titulo
            if formato is None
            else st.column_config.NumberColumn(titulo, format=formato)
            for campo, (titulo, formato) in colunas.items()
        },
    )


COLUNAS_RANKING = {
    "posicao": ("Posição", None),
    "municipio": ("Município", None),
    "estado_sigla": ("UF", None),
    "regiao": ("Região", None),
    "nota_final": ("Nota final", "%.2f"),
    "populacao": ("População", "localized"),
    "pib_per_capita": ("PIB per capita (R$)", "localized"),
    "crescimento_pct": ("Crescimento (%)", "%.2f"),
    "nota_crescimento": ("Nota crescimento", "%.1f"),
    "nota_pib_per_capita": ("Nota PIB per capita", "%.1f"),
    "nota_populacao": ("Nota população", "%.1f"),
}
COLUNAS_MUNICIPIO = {
    "municipio": ("Município", None),
    "estado_sigla": ("UF", None),
    "populacao": ("População", "localized"),
    "pib_per_capita": ("PIB per capita (R$)", "localized"),
    "pib_per_capita_uf": ("PIB per capita do estado (R$)", "localized"),
    "crescimento_pct": ("Crescimento (%)", "%.2f"),
}


def ultimo_mes_completo(macro):
    linhas = [linha for linha in macro if linha["recomendacao"]]
    if not linhas:
        return None, {}
    mes = max(linha["mes"] for linha in linhas)
    return mes, {linha["indicador"]: linha for linha in linhas if linha["mes"] == mes}


def mostrar_sinais(sinais):
    for coluna, (indicador, (nome, unidade, unidade_variacao)) in zip(
        st.columns(len(INDICADORES)), INDICADORES.items(), strict=True
    ):
        linha = sinais[indicador]
        casas = 2
        valor = formatar(linha["valor"], casas)
        valor = f"R$ {valor}" if unidade == "R$" else f"{valor}{unidade}"
        coluna.metric(
            nome,
            valor,
            f"{formatar(linha['variacao_12m'], 2)} {unidade_variacao} em 12 meses",
            delta_color="inverse",
        )
        coluna.write(ICONES[linha["sinal"]])


def mostrar_visao_geral(dados):
    st.subheader("Os 5 municípios recomendados")
    for linha in dados["ranking"][:5]:
        with st.container(border=True):
            st.markdown(
                f"**{linha['posicao']}º {linha['municipio']} ({linha['estado_sigla']})** · "
                f"nota {formatar(linha['nota_final'], 1)}"
            )
            st.caption(
                f"Cresceu {formatar(linha['crescimento_pct'], 2)}% "
                f"(nota {formatar(linha['nota_crescimento'])}) · "
                f"PIB per capita de R$ {formatar(linha['pib_per_capita'])} "
                f"(nota {formatar(linha['nota_pib_per_capita'])}) · "
                f"{formatar(linha['populacao'])} habitantes "
                f"(nota {formatar(linha['nota_populacao'])})"
            )

    st.subheader("Expandir agora ou esperar?")
    mes, sinais = ultimo_mes_completo(dados["macro"])
    if mes is None:
        st.warning("Ainda não há um mês completo para recomendar.")
        return
    recomendacao = sinais["selic_meta"]["recomendacao"]
    favoraveis = sum(sinais[i]["sinal"] == "favoravel" for i in INDICADORES)
    mensagem = (
        f"**{recomendacao.capitalize()}.** Em {formatar_mes(mes)}, {favoraveis} de 3 indicadores "
        "estavam favoráveis na comparação com 12 meses antes. São precisos pelo menos 2 para "
        "expandir agora."
    )
    (st.success if recomendacao == "expandir agora" else st.warning)(mensagem)
    mostrar_sinais(sinais)


def mostrar_ranking(dados):
    ranking = dados["ranking"]
    coluna_regiao, coluna_estado = st.columns(2)
    regiao = coluna_regiao.selectbox(
        "Região", [TODOS, *sorted({linha["regiao"] for linha in ranking})], key="regiao"
    )
    if regiao != TODOS:
        ranking = [linha for linha in ranking if linha["regiao"] == regiao]
    estado = coluna_estado.selectbox(
        "Estado",
        [TODOS, *sorted({linha["estado_sigla"] for linha in ranking})],
        key="estado",
    )
    if estado != TODOS:
        ranking = [linha for linha in ranking if linha["estado_sigla"] == estado]

    quantidade = st.radio("Mostrar", ["10 primeiros", TODOS], horizontal=True)
    st.caption(
        f"{len(ranking)} municípios no filtro. A posição é a do ranking nacional."
    )
    mostrar_tabela(ranking if quantidade == TODOS else ranking[:10], COLUNAS_RANKING)


def mostrar_municipios(dados):
    municipios = {linha["municipio_id"]: linha for linha in dados["municipios"]}
    codigo = st.selectbox(
        "Município",
        list(municipios),
        index=None,
        placeholder="Digite o nome da cidade",
        format_func=lambda c: (
            f"{municipios[c]['municipio']} ({municipios[c]['estado_sigla']})"
        ),
    )
    if codigo is None:
        return
    linha = municipios[codigo]
    colunas = st.columns(4)
    colunas[0].metric(
        f"População {linha['ano_populacao']}", formatar(linha["populacao"])
    )
    colunas[1].metric(
        f"PIB {linha['ano_pib']} (R$)", abreviar_pib(linha["pib_mil_reais"])
    )
    colunas[2].metric("PIB per capita (R$)", formatar(linha["pib_per_capita"]))
    colunas[3].metric(
        f"Crescimento {linha['ano_inicial']}–{linha['ano_populacao']} (%)",
        formatar(linha["crescimento_pct"], 2),
    )
    st.write(f"PIB per capita do estado: R$ {formatar(linha['pib_per_capita_uf'])}")
    if linha["elegivel"]:
        posicao = next(
            r["posicao"] for r in dados["ranking"] if r["municipio_id"] == codigo
        )
        st.success(f"Está no ranking, na posição {posicao}.")
    else:
        st.info(f"Fora do ranking: {linha['motivo_exclusao']}.")


def mostrar_destaques(dados):
    medias = [linha for linha in dados["municipios"] if linha["elegivel"]]

    st.subheader("Cidades médias com PIB per capita acima do estado")
    acima = sorted(
        (linha for linha in medias if linha["acima_media_uf"]),
        key=lambda linha: linha["pib_per_capita"],
        reverse=True,
    )
    estado = st.selectbox(
        "Estado",
        [TODOS, *sorted({linha["estado_sigla"] for linha in acima})],
        key="estado_destaque",
    )
    if estado != TODOS:
        acima = [linha for linha in acima if linha["estado_sigla"] == estado]
    st.caption(f"{len(acima)} municípios.")
    mostrar_tabela(acima, COLUNAS_MUNICIPIO)

    st.subheader("Cidades médias que mais cresceram em população")
    cresceram = sorted(medias, key=lambda linha: linha["crescimento_pct"], reverse=True)
    mostrar_tabela(cresceram[:20], COLUNAS_MUNICIPIO)


def mostrar_economia(dados):
    _, sinais = ultimo_mes_completo(dados["macro"])
    perguntas = {
        "selic_meta": "A Selic subiu ou caiu? Está mais caro financiar?",
        "ipca_12m": "A inflação está acelerando ou desacelerando?",
        "cambio_usd": "O dólar subiu, encarecendo equipamentos e importados?",
    }
    respostas = {
        "selic_meta": {
            "favoravel": "Caiu em 12 meses: financiar ficou mais barato.",
            "desfavoravel": "Subiu em 12 meses: financiar ficou mais caro.",
            "estavel": "Está igual à de 12 meses antes.",
        },
        "ipca_12m": {
            "favoravel": "Desacelerando em relação a 12 meses antes.",
            "desfavoravel": "Acelerando em relação a 12 meses antes.",
            "estavel": "Igual à de 12 meses antes.",
        },
        "cambio_usd": {
            "favoravel": "Caiu em 12 meses: importados ficaram mais baratos.",
            "desfavoravel": "Subiu em 12 meses: importados ficaram mais caros.",
            "estavel": "Está igual ao de 12 meses antes.",
        },
    }
    for indicador, pergunta in perguntas.items():
        nome, unidade, _ = INDICADORES[indicador]
        st.subheader(pergunta)
        if indicador in sinais:
            linha = sinais[indicador]
            st.write(
                f"{ICONES[linha['sinal']]} · {respostas[indicador][linha['sinal']]}"
            )
        serie = [linha for linha in dados["macro"] if linha["indicador"] == indicador]
        st.line_chart(
            {
                "Mês": [linha["mes"] for linha in serie],
                nome: [linha["valor"] for linha in serie],
            },
            x="Mês",
            y=nome,
            y_label=unidade,
        )
        if serie and serie[-1]["mes_parcial"]:
            st.caption(f"{formatar_mes(serie[-1]['mes'])} é um mês parcial.")


def mostrar_metodo(dados):
    exemplo = dados["ranking"][0]
    st.subheader("Como a nota é calculada")
    st.markdown(
        "Entram no ranking os municípios com **50 mil a 500 mil habitantes** e com os três "
        "critérios disponíveis. Cada critério vira uma nota de 0 a 100 pelo percentil entre os "
        "participantes: 100 é o maior valor, 0 é o menor.\n\n"
        "| Critério | Peso | Anos de referência |\n|---|---:|---|\n"
        f"| Crescimento populacional | {exemplo['peso_crescimento']:.0%} | "
        f"{exemplo['ano_inicial']} → {exemplo['ano_populacao']} |\n"
        f"| PIB per capita | {exemplo['peso_pib_per_capita']:.0%} | "
        f"PIB {exemplo['ano_pib']} ÷ população {exemplo['ano_populacao_pib']} |\n"
        f"| População | {exemplo['peso_populacao']:.0%} | {exemplo['ano_populacao']} |\n\n"
        "Selic, dólar e IPCA são nacionais e **não entram na nota**. A recomendação é "
        "**expandir agora** quando pelo menos 2 dos 3 melhoraram (caíram) em 12 meses; "
        "nos demais casos, **esperar**."
    )
    st.subheader("Limitações")
    st.markdown(
        "- O ranking é uma **triagem de municípios**, não uma decisão de investimento nem a "
        "indicação de um ponto.\n"
        "- PIB per capita **não é** renda das famílias nem poder de compra.\n"
        f"- O PIB municipal ({exemplo['ano_pib']}) é mais antigo que a população "
        f"({exemplo['ano_populacao']}); o PIB per capita usa a população de "
        f"{exemplo['ano_populacao_pib']}.\n"
        "- A janela de crescimento é curta, para não misturar estimativas anteriores e "
        "posteriores ao Censo 2022.\n"
        "- Ficam de fora concorrentes, aluguel, fluxo de pedestres, logística, dados internos "
        "da rede e previsão de vendas."
    )
    st.caption(
        "Fontes: IBGE (localidades, população, PIB, IPCA) e Banco Central (Selic, dólar)."
    )


def main():
    st.set_page_config(page_title="Radar de Expansão", page_icon="📍", layout="wide")
    st.title("📍 Radar de Expansão")
    st.caption(
        "Municípios médios em crescimento para novas unidades da rede de farmácias."
    )

    try:
        dados = carregar_gold()
    except (psycopg.Error, KeyError, FileNotFoundError):
        st.error(
            "Não foi possível ler o banco. Confira a DATABASE_URL nos segredos do app."
        )
        st.stop()
    if not dados["ranking"]:
        st.warning("A gold está vazia. Rode o pipeline antes de abrir o dashboard.")
        st.stop()

    atualizado = dados["ranking"][0]["calculado_em"].astimezone(
        ZoneInfo("America/Sao_Paulo")
    )
    st.caption(f"Dados calculados em {atualizado:%d/%m/%Y às %H:%M}.")

    paginas = {
        "Visão geral": mostrar_visao_geral,
        "Ranking": mostrar_ranking,
        "Municípios": mostrar_municipios,
        "Destaques": mostrar_destaques,
        "Economia": mostrar_economia,
        "Como calculamos": mostrar_metodo,
    }
    for aba, mostrar in zip(st.tabs(list(paginas)), paginas.values(), strict=True):
        with aba:
            mostrar(dados)


main()
