"""Testes da gold sem banco: limites, nomes e regras do SQL contra o PRD, a metodologia e o spec.

Os números são provados no dev: `python -m src.transformacao.executar` e as checagens do spec §10.
"""

import re

import pytest

from src.banco import migrar
from src.transformacao import executar


def sql_de(arquivo: str) -> str:
    (migration,) = [m for m in migrar.listar_migrations() if m.arquivo == arquivo]
    return " ".join(re.sub(r"--.*", "", migration.sql).split())


GOLD = sql_de("R30__fn_carregar_gold.sql")


def test_nenhum_ano_fixo_na_funcao():
    """Só o nome da coluna `populacao_censo_2022` pode ter ano."""
    assert re.findall(r"\b(?:19|20)\d\d\b", GOLD) == []
    assert set(re.findall(r"\w*(?:19|20)\d\d\w*", GOLD)) == {"populacao_censo_2022"}


def test_mes_atual_e_o_de_sao_paulo():
    assert "now() at time zone 'America/Sao_Paulo'" in GOLD
    assert "current_date" not in GOLD


@pytest.mark.parametrize(
    ("limite", "valor"),
    [
        ("c_juros_pp", "1.0"),
        ("c_teto_inflacao", "4.5"),
        ("c_alta_cambio_pct", "10.0"),
        ("c_margem_pp", "-2.0"),
        ("c_anos_crescimento", "4"),
    ],
)
def test_limites_do_semaforo_e_da_janela_do_pib(limite, valor):
    """prd.md §5.6 e spec D-12."""
    assert re.search(rf"{limite} constant \w+ := ([-\d.]+);", GOLD)[1] == valor


@pytest.mark.parametrize(
    "sinal",
    [
        "r.selic_var_12m_pp <= -c_juros_pp then 'verde'",
        "r.selic_var_12m_pp >= c_juros_pp then 'vermelho'",
        "r.ipca_12m <= c_teto_inflacao then 'verde' when r.ipca_12m < r.ipca_3m_antes then 'amarelo'",
        "r.cambio_var_12m_pct <= 0 then 'verde' "
        "when r.cambio_var_12m_pct <= c_alta_cambio_pct then 'amarelo' else 'vermelho'",
        "r.spread_farma_vs_geral_pp >= 0 then 'verde' "
        "when r.spread_farma_vs_geral_pp >= c_margem_pp then 'amarelo' else 'vermelho'",
        "p.pontuacao >= 2 then 'Favorável' when p.pontuacao <= -2 then 'Cautela' else 'Neutro'",
    ],
)
def test_sinais_e_leitura_do_semaforo(sinal):
    assert sinal in GOLD


def test_pesos_filtros_e_penalidade_vem_da_metodologia():
    """Todo item que a gold procura existe no seed, e nenhum peso ou filtro aparece na função."""
    seed = next(m.sql for m in migrar.listar_migrations() if "insert into gold.metodologia_ranking" in m.sql)
    itens = set(re.findall(r"t\.item_id = '(\w+)'", GOLD))
    assert len(itens) == 13
    assert all(f"'{item}'" in seed for item in itens)
    ranking = GOLD[GOLD.index("etapa := 'ranking_expansao'") : GOLD.index("etapa := 'contexto_macro'")]
    assert not re.search(r"\b(0\.\d+|50000|500000)\b", ranking)


def test_metodologia_incompleta_ou_ranking_vazio_desfaz_a_carga():
    """O erro vem antes do truncate; no ranking, desfaz a transação e a versão anterior continua valendo."""
    inicio = GOLD.index("truncate ")
    assert "está sem peso, faixa de população ou penalidade" in GOLD[:inicio]
    assert "O ranking ficou vazio ou com cidade sem nota" in GOLD[inicio:]


def test_poder_de_compra_usa_a_renda_das_familias():
    """prd.md §5.2: o PIB por habitante fica no alerta e no aviso, nunca na nota nem na elegibilidade."""
    ranking = GOLD[
        GOLD.index("etapa := 'ranking_expansao'") : GOLD.index("gravadas as ( insert into gold.ranking")
    ]
    assert "order by a.renda_mensal_por_pessoa_reais" in ranking
    assert "pib" not in ranking


def test_motivos_na_ordem_do_prd():
    motivos = re.findall(r"then '(\w+)'", GOLD[GOLD.index("avaliadas as (") : GOLD.index("notas as (")])
    assert motivos == ["capital", "regiao_atual_do_cliente", "fora_da_faixa", "dados_insuficientes"]


def test_regiao_do_cliente_e_aviso_ausentes_param_a_carga():
    inicio = GOLD[: GOLD.index("truncate ")]
    assert "A região do cliente em gold.metodologia_ranking não existe na lista do IBGE" in inicio
    assert "sem o limite do aviso de PIB atípico" in inicio


def test_recomendacao_nao_muda_a_nota_nem_a_posicao():
    """prd.md §5.7: a região imediata só entra depois das posições prontas, e pelo código, não pelo nome."""
    assert "partition by p.regiao_imediata_id order by p.nacional, p.municipio_id" in GOLD
    assert "v.lugar_na_regiao <= v_por_regiao" in GOLD and "c.posicao <= v_lojas" in GOLD
    notas = GOLD[GOLD.index("notas as (") : GOLD.index("por_regiao as (")]
    assert "partition by b.regiao_imediata" not in notas and "regiao_imediata_nome" not in notas
    assert "v_por_regiao" not in notas and "v_lojas" not in notas


def test_ritmo_de_abertura_segue_a_leitura_e_o_prd():
    """prd.md §5.6: Favorável 5, Neutro 2, Cautela no máximo 1. Os números ficam no seed."""
    assert (
        "case when l.leitura = 'Cautela' then v_cautela "
        "when l.leitura = 'Favorável' and a.leitura = 'Favorável' then v_lojas else v_neutro end" in GOLD
    )
    assert "v_cautela <= v_neutro and v_neutro <= v_lojas) is not true" in GOLD[: GOLD.index("truncate ")]
    seed = sql_de("R12__gold_seeds.sql")
    for item, minimo, maximo in (
        ("recomendacao_lojas", "null", "5"),
        ("ritmo_neutro", "null", "2"),
        ("ritmo_cautela", "0", "1"),
    ):
        assert re.search(rf"\('{item}', 'recomendacao', '[^']+', '[^']+', {minimo}, {maximo}, null,", seed)


def test_todo_ritmo_conta_as_lojas_ja_abertas():
    """prd.md §5.6: o número é o total do plano. Sem dizer isso, "2 lojas" se lê como "mais 2"."""
    frases = GOLD[GOLD.index("|| '. Leitura: '") :]
    assert frases.count("contando as já abertas") == 4  # 1º mês Favorável, Favorável, Cautela e Neutro


def test_mes_anterior_e_o_do_calendario():
    """Se faltar dado no mês anterior, ele não vira "o último mês com dado": fica vazio e não confirma."""
    assert "left join leituras a on a.ano_mes = (l.ano_mes - interval '1 month')::date" in GOLD
    assert "lag(l.leitura" not in GOLD
    assert "when l.leitura = 'Favorável' and l.lojas < v_lojas then" in GOLD  # o texto explica a espera


def test_recomendacao_incompleta_desfaz_a_carga():
    inicio = GOLD.index("truncate ")
    assert "sem o número de lojas ou o limite por região" in GOLD[:inicio]
    assert "Há cidade elegível sem região imediata" in GOLD[inicio:]
    assert "Não há regiões para recomendar" in GOLD[inicio:]


def test_so_a_nota_final_e_arredondada():
    """A Q14 refaz a conta a partir da nota base: arredondar a base mudaria algumas notas."""
    assert "round(b.base_oficial * b.fator, 1) as nota_final" in GOLD
    assert "p.base_oficial, p.fator, p.nota_final" in GOLD


def test_macro_nao_entra_na_nota_da_cidade():
    """PN-07."""
    ranking = GOLD[GOLD.index("etapa := 'ranking_expansao'") : GOLD.index("etapa := 'contexto_macro'")]
    assert not re.search(r"selic|cambio|ipca|fato_indicador_macro", ranking)


def test_carga_nao_apaga_a_metodologia_e_o_app_nao_a_executa():
    (apagadas,) = re.findall(r"truncate ([^;]+);", GOLD)
    assert "metodologia" not in apagadas
    assert "revoke execute on function gold.fn_carregar_gold() from public" in GOLD


RANKING = [
    {
        "posicao_nacional": 1,
        "cidade": "Alfa-SP",
        "nota_base": 90,
        "alerta": "sim",
        "aviso": "PIB atípico",
        "nota_final": 81,
        "posicao_sem_penalidade": 1,
        "posicao_pesos_iguais": 3,
    }
]


@pytest.mark.parametrize(("mantidas", "leitura"), [(7, "estável"), (6, "sensível aos pesos")])
def test_resumo_mostra_top_10_penalidade_e_estabilidade(monkeypatch, capsys, mantidas, leitura):
    respostas = {
        executar.TOP_10: RANKING,
        executar.ESTABILIDADE: [{"com_pesos_iguais": mantidas, "sem_penalidade": 9}],
        executar.SAIRAM_PELA_PENALIDADE: [
            {"cidade": "Beta-MG", "posicao_sem_penalidade": 5, "posicao_nacional": 32}
        ],
        executar.MOMENTO: [],
        executar.RECOMENDADAS: [
            {
                "posicao_recomendada": lugar,
                "posicao_nacional": posicao,
                "cidade": cidade,
                "nota_final": 81,
                "regiao_imediata_nome": "Alfa",
                "por_regiao": 1,
            }
            for lugar, posicao, cidade in ((1, 1, "Alfa-SP"), (None, 2, "Gama-SP"))
        ],
    }
    monkeypatch.setattr(executar.db, "executar_sql", lambda _, sql: respostas[sql])
    executar.mostrar_resultado(None)
    saida = capsys.readouterr().out
    assert "Alfa-SP" in saida and "PIB atípico" in saida
    assert re.search(r"1ª loja +Alfa-SP", saida) and re.search(r"pulada +Gama-SP", saida)
    assert f"{mantidas} das 10 continuam no Top 10: {leitura}" in saida
    assert "Sem a penalidade, 9 das 10 continuam" in saida
    assert "Beta-MG (5º para 32º)" in saida
