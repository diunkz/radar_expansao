"""O que ingerir do IBGE, igual à tabela do spec §3.1. Códigos validados em docs/REFERENCIA_APIS.md."""

from dataclasses import dataclass

# Códigos IBGE das 27 UFs: lotes da 9514 e plano B quando o pedido de todos os municípios falha.
UFS = (
    *(11, 12, 13, 14, 15, 16, 17),
    *(21, 22, 23, 24, 25, 26, 27, 28, 29),
    *(31, 32, 33, 35),
    *(41, 42, 43),
    *(50, 51, 52, 53),
)

LOCALIDADES = ("regioes", "estados", "municipios")


@dataclass(frozen=True)
class Agregado:
    """Uma tabela do IBGE e como pedir: uma chamada por período e por item de `localidades`."""

    codigo: str
    variaveis: str
    localidades: tuple[str, ...] = ("N6[all]",)
    classificacao: str | None = None


IDADES_60_MAIS_E_TOTAL = "100362,93095,93096,93097,93098,49108,49109,60040,60041,6653"

AGREGADOS = {
    item.codigo: item
    for item in (
        Agregado("6579", "9324"),  # população estimada, por ano
        Agregado("5938", "37"),  # PIB em mil reais, por ano
        Agregado("4714", "93|6318|614"),  # Censo 2022: população, área e densidade
        Agregado(  # Censo 2022 por idade: com classificação, só cabe 1 UF por chamada
            "9514",
            "93",
            localidades=tuple(f"N6[N3[{uf}]]" for uf in UFS),
            classificacao=f"2[6794]|286[113635]|287[{IDADES_60_MAIS_E_TOTAL}]",
        ),
        Agregado(  # IPCA geral e de produtos farmacêuticos, mensal e em 12 meses
            "7060", "63|2265", localidades=("N1[all]",), classificacao="315[7169,7662]"
        ),
    )
}
