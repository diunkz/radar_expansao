"""Configuração por alvo: qual banco usar (dev ou oficial) e como conectar (docs/AMBIENTES.md §1).

Tudo vem de variáveis de ambiente, com o .env da raiz como fonte local. Nada de ref, host
ou senha no código, e nenhuma função daqui imprime a senha.
"""

import os
import re
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
ALVOS = ("dev", "oficial")
PARTES_DA_CONEXAO = ("PROJECT_REF", "POOLER_HOST", "DB_PASSWORD")


class ErroRadar(Exception):
    """Erro previsto do projeto: a mensagem explica o problema e pode ser mostrada na tela."""


class ErroConfiguracao(ErroRadar):
    """Configuração ausente ou inválida; a mensagem diz o que corrigir."""


def carregar_env() -> None:
    """Lê o .env da raiz. Variável que já existe no ambiente tem prioridade."""
    # interpolate=False: uma senha com ${...} chega como foi escrita.
    load_dotenv(RAIZ / ".env", interpolate=False)


def obter_alvo(alvo_cli: str | None = None) -> str:
    """Escolhe o alvo: argumento --alvo, depois SUPABASE_ALVO, senão 'dev'."""
    carregar_env()
    alvo = (alvo_cli or os.getenv("SUPABASE_ALVO") or "dev").strip().lower()
    if alvo not in ALVOS:
        raise ErroConfiguracao(f"Alvo '{alvo}' não existe. Use um destes: {', '.join(ALVOS)}.")
    return alvo


def _valores_do_alvo(alvo: str) -> dict[str, str]:
    """Devolve {nome da variável: valor} do alvo; valor vazio quando falta."""
    carregar_env()
    nomes = [f"{alvo.upper()}_{parte}" for parte in PARTES_DA_CONEXAO]
    return {nome: os.getenv(nome, "").strip() for nome in nomes}


def _ler_conexao(alvo: str) -> tuple[str, str, str]:
    """Lê ref, host e senha do alvo. Acusa de uma vez tudo o que falta, sem repetir valores."""
    valores = _valores_do_alvo(alvo)
    faltando = [nome for nome, valor in valores.items() if not valor]
    if faltando:
        raise ErroConfiguracao(
            f"Falta preencher no .env, para o alvo '{alvo}': {', '.join(faltando)}. Guia: docs/AMBIENTES.md."
        )
    ref, host, senha = valores.values()
    if not re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", host):
        raise ErroConfiguracao(
            f"{alvo.upper()}_POOLER_HOST deve ter só o host, sem https://, usuário, porta ou barra "
            "(no painel: Connect → Session pooler)."
        )
    if not re.fullmatch(r"[A-Za-z0-9]+", ref):
        raise ErroConfiguracao(f"{alvo.upper()}_PROJECT_REF deve ter só letras e números, sem a URL.")
    return ref, host, senha


def url_banco(alvo: str) -> str:
    """Monta a URL do pooler (Session) com SSL. A senha pode ter qualquer caractere."""
    ref, host, senha = _ler_conexao(alvo)
    porta = os.getenv("DB_PORTA") or "5432"
    banco = os.getenv("DB_NOME") or "postgres"
    if not porta.isdigit():
        raise ErroConfiguracao("DB_PORTA deve ser um número (o padrão é 5432).")
    usuario = f"postgres.{ref}"
    return f"postgresql+psycopg2://{usuario}:{quote(senha, safe='')}@{host}:{porta}/{banco}?sslmode=require"


def descrever_alvo(alvo: str) -> str:
    """Texto para o início de todo script que conecta, ex.: 'ALVO: dev (ref ab…yz)'."""
    ref, _, _ = _ler_conexao(alvo)
    return f"ALVO: {alvo} (ref {ref[:2]}…{ref[-2:]})"


def ocultar_segredos(texto: str) -> str:
    """Tira senha, ref, host e IP, dos dois alvos, de uma mensagem de erro antes de mostrar."""
    for alvo in ALVOS:
        for nome, valor in _valores_do_alvo(alvo).items():
            for forma in filter(None, {valor, quote(valor, safe="")}):
                texto = texto.replace(forma, f"<{nome}>")
    texto = re.sub(r"\((?:[0-9a-fA-F]*:){2,}[0-9a-fA-F.:]*\)", "(<ip>)", texto)
    return re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<ip>", texto)
