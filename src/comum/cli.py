"""Saída padrão dos comandos `python -m src...`: erro claro, sem traceback e sem segredo."""

import sys
from collections.abc import Callable

from sqlalchemy.exc import SQLAlchemyError

from src.comum.config import ErroConfiguracao, ErroRadar, ocultar_segredos


def executar_cli(funcao: Callable[[], int | None]) -> int:
    """Roda o comando e devolve o código de saída: o da função (None vale 0) ou 1 em erro conhecido.

    O erro do banco traz host, usuário e IP; aqui eles são trocados antes de ir para a tela,
    porque essa saída costuma ser colada em prompt, issue ou print.
    """
    try:
        return funcao() or 0
    except ErroConfiguracao as erro:
        print(f"Erro de configuração: {erro}", file=sys.stderr)
        return 1
    except ErroRadar as erro:
        print(f"Erro: {ocultar_segredos(str(erro))}", file=sys.stderr)
        return 1
    except SQLAlchemyError as erro:
        detalhe = ocultar_segredos(str(getattr(erro, "orig", None) or erro)).strip()
        print(f"Erro no banco: {detalhe}", file=sys.stderr)
        return 1
