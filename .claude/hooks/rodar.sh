#!/usr/bin/env bash
# Launcher dos hooks: acha um Python que funcione e roda o script pedido com ele.
#
# Uso (em .claude/settings.json): bash "$CLAUDE_PROJECT_DIR/.claude/hooks/rodar.sh" proteger.py
#
# Ordem: RADAR_PYTHON (caminho da máquina, em .claude/settings.local.json), a .venv do
# projeto, py -3, python3, python. Cada um é testado de verdade: no Windows, `python` e
# `python3` podem ser só atalhos da Microsoft Store, que existem no PATH mas não rodam.
#
# Na dúvida, o proteger.py bloqueia: se não houver Python ou se ele quebrar, a saída é 2.
# Os outros hooks só avisam. Usa só comandos internos do bash, sem depender do PATH.

script="$1"
hooks="${0%/*}"
raiz="$hooks/../.."

export PYTHONUTF8=1 # mensagens com acento chegam inteiras no Windows

funciona() {
  # </dev/null: o teste não pode consumir o evento que vem na entrada padrão.
  "$@" -c 'import sys; sys.exit(sys.version_info < (3, 11))' </dev/null >/dev/null 2>&1
}

rodar() {
  "$@" "$hooks/$script"
  local saida=$?
  # Para o Claude Code, só a saída 2 bloqueia; um erro do Python (1) deixaria o comando passar.
  if [ "$script" = "proteger.py" ] && [ "$saida" -ne 0 ]; then exit 2; fi
  exit "$saida"
}

for python in "$RADAR_PYTHON" "$raiz/.venv/Scripts/python.exe" "$raiz/.venv/bin/python"; do
  if [ -n "$python" ] && funciona "$python"; then rodar "$python"; fi
done
if funciona py -3; then rodar py -3; fi
if funciona python3; then rodar python3; fi
if funciona python; then rodar python; fi

echo "Hook $script: nenhum Python 3.11+ funcionou. Crie a .venv (docs/COMO_TRABALHAMOS.md §3) ou ponha o caminho do Python em RADAR_PYTHON, no .claude/settings.local.json." >&2
if [ "$script" = "proteger.py" ]; then
  echo "Bloqueado por segurança: sem Python, o hook não consegue conferir a ação." >&2
  exit 2
fi
exit 0
