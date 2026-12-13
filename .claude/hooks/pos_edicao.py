"""Hook PostToolUse do Claude Code: formata e confere o .py que a IA acabou de editar.

Roda `ruff format` e `ruff check --fix` só no arquivo editado. Se sobrar erro,
sai com código 2 e devolve a lista para o Claude corrigir. Usa o ruff da .venv do projeto,
mesmo com ela desativada; sem ruff nenhum, avisa e não bloqueia. Quem chama é o rodar.sh.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def achar_ruff(raiz: Path) -> str | None:
    """Prefere o ruff da .venv (Windows ou Linux/Mac); se não houver, o do PATH."""
    for relativo in (".venv/Scripts/ruff.exe", ".venv/bin/ruff"):
        if (raiz / relativo).is_file():
            return str(raiz / relativo)
    return shutil.which("ruff")


def main() -> int:
    try:
        # Em bytes: o json detecta UTF-8. No Windows, sys.stdin usaria cp1252 e quebraria caminhos com acento.
        evento = json.load(sys.stdin.buffer)
    except ValueError:
        return 0

    caminho = (evento.get("tool_input") or {}).get("file_path", "")
    if not caminho.endswith(".py") or not Path(caminho).resolve().is_relative_to(RAIZ):
        return 0

    ruff = achar_ruff(RAIZ)
    if ruff is None:
        print(
            "Aviso: ruff não encontrado. Crie a .venv (docs/COMO_TRABALHAMOS.md §3).",
            file=sys.stderr,
        )
        return 0

    subprocess.run([ruff, "format", "--quiet", caminho], check=False)
    resultado = subprocess.run(
        [ruff, "check", "--fix", "--quiet", "--output-format", "concise", caminho],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if resultado.returncode != 0:
        print(
            "ruff encontrou problemas que precisam de correção:\n" + resultado.stdout[-3000:], file=sys.stderr
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
