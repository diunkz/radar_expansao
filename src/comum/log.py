"""Log padrão do projeto: data, nível e módulo."""

import logging
import os

from src.comum.config import carregar_env


def obter_logger(nome: str) -> logging.Logger:
    """Devolve o logger do módulo. O nível vem de LOG_NIVEL (padrão INFO)."""
    carregar_env()
    logging.basicConfig(format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    logger = logging.getLogger(nome)
    logger.setLevel((os.getenv("LOG_NIVEL") or "INFO").upper())
    return logger
