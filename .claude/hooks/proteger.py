"""Hook PreToolUse do Claude Code: bloqueia ações perigosas antes de acontecerem.

Lê o JSON do evento na entrada padrão. Sai com código 2 (bloqueia) e explica o motivo
no stderr, que o Claude recebe como feedback. Código 0 = segue. Quem chama é o rodar.sh.

A linha é separada em comandos simples (respeitando aspas) e cada um é conferido:
1. Segredo: citar o .env ou o secrets.toml bloqueia, seja qual for o programa. Só passam os
   comandos que não abrem o arquivo (ls, test, git status, texto de commit, padrão do grep...).
2. Busca ampla: grep -r, rg -uu, find e Get-ChildItem que chegam ao .env sem citar o nome dele.
3. git push na main ou com força, rm -rf e escrita destrutiva na bronze (também pelo MCP).

É uma barreira contra descuido, não um cofre: um comando montado para esconder o nome passa.
"""

import json
import os
import re
import shlex
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
NOMES_DE_SEGREDO = (".env", ".env.oficial", "secrets.toml")

# Caminho de arquivo (Read, Edit, Write...): .env, .env.qualquercoisa menos .env.example, secrets.toml.
SEGREDOS = re.compile(r"(^|[\\/])(\.env(\.(?!example$)[^\\/]*)?|secrets\.toml)$", re.IGNORECASE)

# Citação dentro de um comando. Pega curingas (.env*, .en?), mas não .venv, process.env nem os .example.
CITA_SEGREDO = re.compile(
    r"(?<!\w)\.env(?!\.example\b)(?![\w-])|(?<!\w)\.(?:e|en)[?*\[]"
    r"|\bsecrets\.(?:toml\b(?!\.example\b)|\*)|\bdotenv_values\b",
    re.IGNORECASE,
)

MOTIVO_SEGREDO = (
    "Este comando cita o .env ou o secrets.toml, que a IA não lê, copia nem edita (agents.md §4). "
    "Use .env.example como referência dos nomes. Para escrever um texto que fala do .env, use Edit ou Write."
)
MOTIVO_BUSCA = (
    "Esta busca também lê o .env ou o secrets.toml. Use a ferramenta Grep sem glob amplo, git grep, "
    "uma subpasta (docs, src) ou um filtro como --include=*.py."
)
MOTIVO_FORCA = "git push --force é proibido (agents.md §4)."
MOTIVO_MAIN = "Não faça push direto na main: abra um PR (agents.md §7)."
MOTIVO_RM = "rm -rf bloqueado pelo hook do projeto."
MOTIVO_REMOVE_ITEM = "Remove-Item -Recurse -Force bloqueado pelo hook do projeto."
MOTIVO_BRONZE = (
    "A bronze é append-only: nada de delete/update/truncate/drop (agents.md §4). "
    "A única exceção é o update em bronze.log_execucao, escrito em SQL, para fechar o lote."
)

# Vale para o terminal (psql) e para o SQL enviado pelos MCPs do Supabase e do n8n.
ASPAS = r"[\"'`\\]*"
OUTROS_DA_LISTA = r"(?:[\w.\"'`\\]+\s*,\s*)*"  # truncate silver.x, bronze.y
TABELA_DA_BRONZE = rf"{ASPAS}(?:bronze{ASPAS}\.|(?:api_respostas|log_execucao)\b)"
TABELA_DO_LOG = rf"{ASPAS}(?:bronze{ASPAS}\.{ASPAS})?log_execucao\b"  # aceita update (spec §4.1)
MESMO_INSERT = r"(?:(?!\binsert\s+into\b)[^;])*"  # até o ; ou o próximo insert
ESCRITA_NA_BRONZE = re.compile(
    rf"\b(?:delete\s+from|merge\s+into)\s+(?:only\s+)?{TABELA_DA_BRONZE}"
    rf"|\bupdate\s+(?:only\s+)?(?!{TABELA_DO_LOG}){TABELA_DA_BRONZE}"
    rf"|\binsert\s+into\s+(?!{TABELA_DO_LOG}){TABELA_DA_BRONZE}"
    rf"{MESMO_INSERT}\bon\s+conflict\b{MESMO_INSERT}\bdo\s+update\b"
    rf"|\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?{TABELA_DA_BRONZE}[^;]*\b(?:drop|rename)\b"
    r"|\b(?:truncate(?:\s+table)?|drop\s+table(?:\s+if\s+exists)?)\s+(?:only\s+)?"
    rf"{OUTROS_DA_LISTA}(?:only\s+)?{TABELA_DA_BRONZE}"
    rf"|\bdrop\s+schema\s+(?:if\s+exists\s+)?{OUTROS_DA_LISTA}{ASPAS}bronze\b",
    re.IGNORECASE,
)
# Os nós Postgres e Supabase do n8n também apagam e alteram sem SQL, pela operação escolhida na tela.
MCP_DO_N8N = re.compile(r"mcp__.*n8n")  # o local e o n8n Cloud, que pode entrar com outro nome
OPERACAO_DO_N8N = re.compile(r"\boperation\W{1,12}(?:delete(?:Table)?|update|upsert)\b")
CITA_BRONZE = re.compile(r"\b(?:bronze|api_respostas|log_execucao)\b", re.IGNORECASE)
REMOVE_ITEM = re.compile(
    r"\b(?:Remove-Item|rm|ri|del|erase|rd|rmdir)\b(?=.*\s-r\w*)(?=.*\s-fo\w*)", re.IGNORECASE | re.DOTALL
)

# --- separar a linha em comandos simples ----------------------------------------------------------

# Trechos entre aspas, escapes e redirecionamentos (2>&1) são consumidos sem separar; o grupo 1 separa.
PEDACO = re.compile(
    r"""'[^']*'|"(?:\\.|[^"\\])*"|\\.|\d*>{1,2}&\d|&>{1,2}|(\|\||&&|\|&?|[;&\n])""", re.DOTALL
)
# Mensagem de commit ou PR em heredoc com 'EOF': é texto puro, o bash não executa nada dentro dele.
TEXTO_EM_HEREDOC = re.compile(
    r"""(\b(?:git\s+commit|gh\s+(?:pr|issue)\s+\w+)\b(?:'[^']*'|"[^"$]*"|[^'"\n;&|$])*"?)"""
    r"""\$\(cat\s+<<-?\s*'(\w+)'\n.*?\n\s*\2\s*\)""",
    re.DOTALL,
)
SUBSTITUICAO = re.compile(r"\$\(([^()]*)\)|`([^`]*)`|<\(([^()]*)\)")
ENTRE_ASPAS_SIMPLES = re.compile(r"'[^']*'")
PREFIXOS = {"if", "then", "else", "elif", "while", "until", "do", "time", "sudo", "command", "env", "nohup"}
PREFIXOS |= {"!", "&", ""}
SHELLS = {"bash", "sh", "zsh", "pwsh", "powershell", "cmd", "eval"}


def separar(comando: str) -> list[tuple[str, str]]:
    """Devolve [(comando simples, separador que vem depois)], sem cortar dentro de aspas."""
    trechos, inicio = [], 0
    for pedaco in PEDACO.finditer(comando):
        if pedaco[1]:
            trechos.append((comando[inicio : pedaco.start()], pedaco[1]))
            inicio = pedaco.end()
    return [*trechos, (comando[inicio:], "")]


def em_palavras(trecho: str, powershell: bool) -> list[str]:
    """Quebra o comando em palavras, sem prefixos como `VAR=x`, `time`, `if` e parênteses."""
    try:
        # No PowerShell a barra invertida é separador de pasta, não escape.
        palavras = shlex.split(trecho, posix=not powershell)
    except ValueError:
        palavras = trecho.split()
    if powershell:
        palavras = [p.strip("'\"") for p in palavras]
    palavras = [p.rstrip(")") if p.count(")") > p.count("(") else p for p in palavras]
    while palavras:
        primeira = palavras[0].lstrip("({")
        if primeira.lower() not in PREFIXOS and not re.match(r"\w+=", primeira):
            return [primeira, *palavras[1:]]
        palavras = palavras[1:]
    return []


def nome_do_programa(palavras: list[str]) -> str:
    return re.split(r"[\\/]", palavras[0])[-1].lower().removesuffix(".exe") if palavras else ""


def argumentos_do_git(palavras: list[str]) -> list[str]:
    """Subcomando do git e o que vem depois, pulando opções globais como `-C pasta`."""
    if nome_do_programa(palavras) != "git":
        return []
    args = palavras[1:]
    while args and args[0].startswith("-"):
        args = args[2:] if args[0] in ("-C", "-c", "--git-dir", "--work-tree") else args[1:]
    return args


# --- pastas ---------------------------------------------------------------------------------------


def resolver(pasta: str, cwd: Path) -> Path:
    pasta = re.sub(r"^(\$PWD|\$\{PWD\}|\$\(pwd\))", ".", pasta)
    pasta = re.sub(r"^\$\{?CLAUDE_PROJECT_DIR\}?", lambda _: RAIZ.as_posix(), pasta)
    if os.name == "nt":  # /c/dev do Git Bash -> c:/dev
        pasta = re.sub(r"^/([a-zA-Z])(?=/|$)", r"\1:/", pasta)
    return Path(cwd, os.path.expanduser(pasta)).resolve()


def alcanca_segredo(pasta: str, cwd: Path, recursivo: bool = True) -> bool:
    """Diz se ler a pasta (e as subpastas) passa pela raiz do projeto ou pela .streamlit."""
    alvo, streamlit = resolver(pasta, cwd), RAIZ / ".streamlit"
    if recursivo:
        return RAIZ.is_relative_to(alvo) or alvo.is_relative_to(streamlit)
    return alvo in (RAIZ, streamlit)


def pega_segredo(padrao: str) -> bool:
    """Diz se o curinga (ex.: *, *.toml, *.{py,toml}) inclui o nome de um arquivo de segredo."""
    base = re.split(r"[\\/]", padrao)[-1]
    chaves = re.search(r"\{([^{}]*)\}", base)
    opcoes = [base.replace(chaves[0], o) for o in chaves[1].split(",")] if chaves else [base]
    return any(fnmatch(nome, opcao) for opcao in opcoes for nome in NOMES_DE_SEGREDO)


# --- 1. citar o segredo ---------------------------------------------------------------------------

BUSCADORES = {"grep", "egrep", "fgrep", "rg"}
SEM_LEITURA = {"ls", "test", "[", "[[", "echo", "printf"}
GIT_SEM_LEITURA = {"check-ignore", "ls-files", "status", "commit"}
# Depois de um `ls .env |`, estes recebem só o nome do arquivo, não o conteúdo.
FILTROS_DE_TEXTO = {"grep", "head", "tail", "wc", "sort"}
EXCLUSAO = re.compile(r"""(--exclude(-dir)?[=\s]|-g\s+(?=['"]?!))\s*('[^']*'|"[^"]*"|\S+)""")
TEXTO_DE_ARQUIVO = {"-F", "--file", "--body-file"}


def ler_busca(palavras: list[str]) -> dict:
    """Interpreta os argumentos do grep/rg: o que é padrão, o que é pasta e o que é filtro."""
    busca = {"recursivo": False, "pastas": [], "incluir": [], "excluir": [], "arquivos": []}
    soltas, padrao_em_opcao, sem_ignorar, ocultos = [], False, False, False
    itens = iter(palavras[1:])
    for item in itens:
        redirecionamento = re.match(r"\d*[<>]{1,2}(&\d)?", item)
        if redirecionamento:
            resto = item[redirecionamento.end() :]
            if not redirecionamento[1]:
                busca["arquivos"].append(resto or next(itens, ""))
        elif item.startswith("--"):
            nome, igual, valor = item.partition("=")
            if nome in ("--include", "--exclude", "--exclude-dir", "--glob", "--regexp", "--file", "--type"):
                valor = valor if igual else next(itens, "")
            busca["recursivo"] |= nome in ("--recursive", "--dereference-recursive")
            sem_ignorar |= nome == "--no-ignore"
            ocultos |= nome == "--hidden"
            padrao_em_opcao |= nome in ("--regexp", "--file")
            if nome in ("--include", "--glob"):
                busca["excluir" if valor.startswith("!") else "incluir"].append(valor.lstrip("!"))
            elif nome.startswith("--exclude"):
                busca["excluir"].append(valor)
            elif nome == "--file":
                busca["arquivos"].append(valor)
        elif item.startswith("-") and len(item) > 1:
            # Opção que leva valor fica no fim do grupo: -A 3, -rne PADRAO, -g '*.py'.
            valor = next(itens, "") if re.fullmatch(r"-[a-zA-Z]*[ABCmefdDgt]", item) else ""
            busca["recursivo"] |= bool(re.search(r"[rR]", item)) or item.startswith("-uu")
            padrao_em_opcao |= item[-1] in "ef"
            if item.endswith("g"):
                busca["excluir" if valor.startswith("!") else "incluir"].append(valor.lstrip("!"))
            elif item.endswith("f"):
                busca["arquivos"].append(valor)
        else:
            soltas.append(item)
    busca["recursivo"] |= sem_ignorar and ocultos
    busca["pastas"] = soltas if padrao_em_opcao else soltas[1:]
    return busca


def destinos_de_escrita(palavras: list[str]) -> list[str]:
    """Arquivos depois de `>` ou `>>`. Um `>` dentro de um texto entre aspas não conta."""
    destinos = []
    for palavra, proxima in zip(palavras, [*palavras[1:], ""], strict=True):
        if ">" in palavra and " " not in palavra:
            destinos.append(palavra.split(">")[-1] or proxima)
    return destinos


def cita_segredo(trecho: str, palavras: list[str], separador: str, seguinte: str, powershell: bool) -> bool:
    """Diz se o comando cita um arquivo de segredo sem ser um dos casos que não abrem o arquivo."""
    programa, git = nome_do_programa(palavras), argumentos_do_git(palavras)
    if programa in BUSCADORES or git[:1] == ["grep"]:
        # O padrão pode falar do .env à vontade; os arquivos e filtros, não.
        busca = ler_busca(git or palavras)
        alvos = busca["pastas"] + busca["arquivos"] + busca["incluir"]
        return any(CITA_SEGREDO.search(alvo) or alvo in (".*", "./.*") for alvo in alvos)

    trecho = EXCLUSAO.sub(" ", trecho)
    citacoes = len(CITA_SEGREDO.findall(trecho))
    if not citacoes:
        return programa not in ("ls", "git") and any(p in (".*", "./.*") for p in palavras[1:])

    # $(...) pode trazer um leitor; `> .env` escreve no arquivo; um pipe pode levar o nome a um leitor.
    if SUBSTITUICAO.search(ENTRE_ASPAS_SIMPLES.sub("", trecho)):
        return True
    if any(CITA_SEGREDO.search(destino) for destino in destinos_de_escrita(palavras)):
        return True
    if separador.startswith("|") and separador != "||" and (powershell or seguinte not in FILTROS_DE_TEXTO):
        return True

    if programa in SEM_LEITURA:
        return False
    if programa == "test-path":
        return citacoes > 1  # if (Test-Path .env) { gc .env }
    if programa == "gh" and palavras[1:2] in (["pr"], ["issue"]):
        return bool(TEXTO_DE_ARQUIVO & set(palavras))
    if git and git[0] in GIT_SEM_LEITURA:
        return bool(TEXTO_DE_ARQUIVO & set(git))
    return not (git[:1] == ["rm"] and "--cached" in git)


# --- 2. busca ampla -------------------------------------------------------------------------------

LEITOR = r"(?:e|f)?grep|rg|cat|head|tail|sed|awk|less|more|cp"
XARGS_COM_LEITOR = re.compile(rf"\bxargs\b.*\b(?:{LEITOR})\b", re.DOTALL)
EXEC_COM_LEITOR = re.compile(rf"\s-(?:exec|execdir|ok)\s+(?:\S*/)?(?:{LEITOR})\b")
LEITORES_PS = {"get-content", "gc", "cat", "type", "more", "select-string", "sls", "findstr"}
LEITORES_PS |= {"copy-item", "copy", "cp", "cpi", "import-csv", "ipcsv"}
LEITOR_PS = re.compile(r"(?<![\w-])(?:" + "|".join(LEITORES_PS) + r")(?![\w-])", re.IGNORECASE)
LISTADORES_PS = {"get-childitem", "gci", "dir", "ls"}


def busca_ampla(trecho: str, palavras: list[str], cwd: Path, resto_do_pipe: str, powershell: bool) -> bool:
    """Pega a busca que chega ao arquivo de segredo sem citar o nome dele."""
    programa = nome_do_programa(palavras)

    if programa in BUSCADORES:
        busca = ler_busca(palavras)
        if not busca["recursivo"] or (busca["incluir"] and not any(map(pega_segredo, busca["incluir"]))):
            return False
        sem_env = any(fnmatch(".env", p) and fnmatch(".env.oficial", p) for p in busca["excluir"])
        sem_secrets = any(fnmatch("secrets.toml", p) or fnmatch(".streamlit", p) for p in busca["excluir"])
        if sem_env and sem_secrets:
            return False
        return any(alcanca_segredo(pasta, cwd) for pasta in busca["pastas"] or ["."])

    if programa == "find" and not powershell:
        if not (XARGS_COM_LEITOR.search(resto_do_pipe) or EXEC_COM_LEITOR.search(trecho)):
            return False
        nomes = [v for o, v in zip(palavras, palavras[1:], strict=False) if o in ("-name", "-iname")]
        if nomes and not any(map(pega_segredo, nomes)):
            return False
        pastas = []
        for palavra in palavras[1:]:
            if palavra.startswith(("-", "!", "(")):
                break
            pastas.append(palavra)
        return any(alcanca_segredo(pasta, cwd) for pasta in pastas or ["."])

    if not powershell:
        return False

    if programa in LEITORES_PS:  # no PowerShell, * inclui arquivos que começam com ponto
        recursivo = any(p.lower() == "/s" for p in palavras)
        for palavra in palavras[1:]:
            if re.search(r"[*?]", palavra) and pega_segredo(palavra):
                pasta = re.split(r"[\\/][^\\/]*$", palavra)[0] if re.search(r"[\\/]", palavra) else "."
                if alcanca_segredo(pasta or "/", cwd, recursivo):
                    return True
        return False

    if programa in LISTADORES_PS and LEITOR_PS.search(resto_do_pipe):
        opcoes = [p.lower() for p in palavras]
        filtros, pastas, itens = [], [], iter(palavras[1:])
        for item in itens:
            if item.lower() in ("-include", "-filter"):
                filtros += next(itens, "").split(",")
            elif item.lower() in ("-path", "-literalpath"):
                pastas.append(next(itens, ""))
            elif not item.startswith("-"):
                pastas.append(item)
        if filtros and not any(map(pega_segredo, filtros)):
            return False
        recursivo = any(o.startswith("-r") or o == "-s" for o in opcoes)
        return any(alcanca_segredo(pasta, cwd, recursivo) for pasta in pastas or ["."])
    return False


# --- 3. git push e rm -----------------------------------------------------------------------------


def branch_atual(cwd: Path) -> str:
    comando = ["git", "-C", str(cwd), "branch", "--show-current"]
    try:
        return subprocess.run(comando, capture_output=True, text=True, timeout=5, check=False).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def motivo_do_push(palavras: list[str], cwd: Path) -> str | None:
    args = argumentos_do_git(palavras)
    if args[:1] != ["push"]:
        return None
    args = [a for a in args[1:] if not re.match(r"\d*[<>]", a)]
    opcoes = [a for a in args if a.startswith("-")]
    refs = [a for a in args if not a.startswith("-")][1:]  # o primeiro é o remoto
    if any(o.startswith("--force") or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", o) for o in opcoes):
        return MOTIVO_FORCA
    if any(ref.startswith("+") for ref in refs):
        return MOTIVO_FORCA
    destinos = [ref.split(":")[-1].removeprefix("refs/heads/") for ref in refs] or ["HEAD"]
    if "HEAD" in destinos:
        destinos.append(branch_atual(cwd))
    if "main" in destinos or "--all" in opcoes or "--mirror" in opcoes:
        return MOTIVO_MAIN
    return None


def eh_rm_rf(palavras: list[str]) -> bool:
    if "rm" not in palavras:  # também pega `xargs rm -rf` e `find -exec rm -rf`
        return False
    opcoes = [p for p in palavras[palavras.index("rm") + 1 :] if p.startswith("-")]
    curtas = "".join(o[1:] for o in opcoes if not o.startswith("--")).lower()
    return ("r" in curtas or "--recursive" in opcoes) and ("f" in curtas or "--force" in opcoes)


# --- decisão --------------------------------------------------------------------------------------


def motivo_no_comando(comando: str, cwd: Path, powershell: bool) -> str | None:
    comando = TEXTO_EM_HEREDOC.sub(r"\1TEXTO", comando)
    if ESCRITA_NA_BRONZE.search(comando):
        return MOTIVO_BRONZE

    trechos = separar(comando)
    for i, (trecho, separador) in enumerate(trechos):
        palavras = em_palavras(trecho, powershell)
        programa = nome_do_programa(palavras)
        seguinte = nome_do_programa(em_palavras(trechos[i + 1][0], powershell)) if separador else ""
        resto_do_pipe = ""
        for j in range(i, len(trechos) - 1):
            if trechos[j][1] not in ("|", "|&"):
                break
            resto_do_pipe += trechos[j + 1][0] + " | "

        if cita_segredo(trecho, palavras, separador, seguinte, powershell):
            return MOTIVO_SEGREDO
        if busca_ampla(trecho, palavras, cwd, resto_do_pipe, powershell):
            return MOTIVO_BUSCA
        if motivo := motivo_do_push(palavras, cwd):
            return motivo
        if eh_rm_rf(palavras):
            return MOTIVO_RM
        if powershell and REMOVE_ITEM.search(trecho):
            return MOTIVO_REMOVE_ITEM

        internos = [p for p in palavras[1:] if " " in p] if programa in SHELLS else []
        internos += [a or b or c for a, b, c in SUBSTITUICAO.findall(ENTRE_ASPAS_SIMPLES.sub("", trecho))]
        for interno in internos:
            if motivo := motivo_no_comando(interno, cwd, powershell):
                return motivo

        if programa in ("cd", "pushd", "set-location", "sl") and len(palavras) > 1:
            cwd = resolver(palavras[1], cwd)
    return None


def destroi_a_bronze_pelo_n8n(entrada: dict) -> bool:
    """Confere a entrada inteira: o SQL pode estar no código do workflow ou numa lista de mudanças."""
    texto = re.sub(r"\\+[nrt]", " ", json.dumps(entrada, ensure_ascii=False))  # \n escrito vira espaço
    if ESCRITA_NA_BRONZE.search(texto):
        return True
    return bool(OPERACAO_DO_N8N.search(texto) and CITA_BRONZE.search(texto))


def motivo_do_bloqueio(evento: dict) -> str | None:
    """Devolve por que a ação não pode acontecer, ou None se pode."""
    ferramenta = evento.get("tool_name", "")
    entrada = evento.get("tool_input") or {}
    cwd = Path(evento.get("cwd") or RAIZ)

    caminho = entrada.get("file_path") or entrada.get("notebook_path") or entrada.get("path") or ""
    if SEGREDOS.search(caminho):
        return (
            f"{caminho} guarda segredos e a IA não lê nem edita esse arquivo. "
            "Use .env.example como referência dos nomes."
        )
    if ferramenta == "Grep":
        # Com glob, a ferramenta Grep ignora o .gitignore e lê o .env; sem glob, não.
        glob = entrada.get("glob") or ""
        if glob and not glob.startswith("!") and pega_segredo(glob) and alcanca_segredo(caminho or ".", cwd):
            return MOTIVO_BUSCA
    if ferramenta.startswith("mcp__") and ESCRITA_NA_BRONZE.search(entrada.get("query") or ""):
        return MOTIVO_BRONZE
    if MCP_DO_N8N.match(ferramenta) and destroi_a_bronze_pelo_n8n(entrada):
        return MOTIVO_BRONZE
    if ferramenta in ("Bash", "PowerShell"):
        return motivo_no_comando(entrada.get("command", ""), cwd, ferramenta == "PowerShell")
    return None


def main() -> int:
    try:
        # Em bytes: o json detecta UTF-8. No Windows, sys.stdin usaria cp1252 e trocaria os acentos.
        evento = json.load(sys.stdin.buffer)
    except ValueError:
        print("Hook proteger.py: não consegui ler o evento; bloqueando por segurança.", file=sys.stderr)
        return 2

    motivo = motivo_do_bloqueio(evento)
    if motivo:
        print(f"Bloqueado: {motivo}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
