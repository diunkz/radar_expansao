"""Testes dos hooks do Claude Code (.claude/hooks): o que bloqueia, o que libera e o launcher."""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
HOOKS = RAIZ / ".claude" / "hooks"
LIBERADO, BLOQUEADO = 0, 2


def carregar(nome: str):
    spec = importlib.util.spec_from_file_location(nome, HOOKS / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


proteger = carregar("proteger")


def motivo(ferramenta: str, **entrada) -> str | None:
    """Por que o hook bloquearia a ação (None = libera), com a IA na raiz do projeto."""
    return proteger.motivo_do_bloqueio({"tool_name": ferramenta, "tool_input": entrada, "cwd": str(RAIZ)})


def fala_de_segredo(texto: str | None) -> bool:
    return texto is not None and (".env" in texto or "segredos" in texto)


# --- .env e secrets.toml bloqueados ---------------------------------------------------------------


@pytest.mark.parametrize("ferramenta", ["Read", "Edit", "Write"])
@pytest.mark.parametrize(
    "caminho", [".env", "C:\\dev\\repo\\.env", "/repo/.env.oficial", ".env.local", ".streamlit/secrets.toml"]
)
def test_arquivo_de_segredo_bloqueado(ferramenta, caminho):
    assert fala_de_segredo(motivo(ferramenta, file_path=caminho))


@pytest.mark.parametrize(
    "comando",
    [
        "cat .env",
        "grep PASSWORD .env",
        "grep -n DEV_ ./.env | head",
        "grep -e DEV_ .env",
        "grep x arquivo > .env",
        "sed -n 1,20p .env",
        "awk 1 .env.oficial",
        "cp .env copia.txt",
        "mv .env x",
        "source .env",
        ". ./.env && env",
        "while read l; do echo $l; done < .env",
        "python -c \"print(open('.env').read())\"",
        'python -c "from dotenv import dotenv_values; print(dotenv_values())"',
        "base64 .streamlit/secrets.toml",
        "cat .env*",
        "cat .en?",
        "cat .*",
        "git add -f .env",
        "git commit -F .env",
        "echo X=1 >> .env",
        'echo X=1 > ".env"',
        "echo X=1>.env",
        "ls .env | xargs cat",
        "cat $(ls .env)",
        "ls $(cat .env)",
        'git commit -m "$(cat .env)"',
        "X=$(grep DEV_ .env)",
        "if [ -f .env ]; then cat .env; fi",
        "bash -c 'cat .env'",
        "find . -name .env -exec cat {} +",
        "cat .env.example .env",
    ],
)
def test_comando_que_toca_segredo_bloqueado(comando):
    assert fala_de_segredo(motivo("Bash", command=comando))


@pytest.mark.parametrize(
    "comando",
    [
        "grep -rn PASSWORD .",
        "grep -rn PASSWORD",
        "grep -R -A 3 PASSWORD ./",
        "grep -rne PASSWORD .",
        "grep -rn PASSWORD 2>/dev/null",
        'grep -rn PASSWORD "$PWD"',
        f'grep -rn PASSWORD "{RAIZ.as_posix()}"',
        f"cd .. && grep -rn PASSWORD {RAIZ.name}",
        "cd docs && grep -rn PASSWORD ..",
        "grep -rn PASSWORD .streamlit",
        "grep -rnE 'PASSWORD|SENHA' .",
        "LC_ALL=C grep -rn PASSWORD .",
        "time grep -rn PASSWORD .",
        "(grep -rn PASSWORD .)",
        "if grep -rq PASSWORD .; then echo achou; fi",
        "rg -uu PASSWORD",
        "rg --no-ignore --hidden PASSWORD .",
        "find . -type f | xargs grep PASSWORD",
        "find . -type f -exec grep -H PASSWORD {} +",
    ],
)
def test_busca_ampla_que_alcanca_o_env_bloqueada(comando):
    assert fala_de_segredo(motivo("Bash", command=comando))


@pytest.mark.parametrize(
    "comando",
    [
        "Get-Content .env",
        "gc .env.oficial",
        "Select-String DEV_ .env",
        "Copy-Item .env x.txt",
        "Get-Item .env | Get-Content",
        "[IO.File]::ReadAllText('.env')",
        "if (Test-Path .env) { Get-Content .env }",
        "Get-ChildItem -Recurse | Select-String PASSWORD",
        "Get-ChildItem -File | Select-String PASSWORD",
        "Get-ChildItem -Recurse -Filter *.toml | Get-Content",
        "Get-ChildItem -Recurse | ForEach-Object { gc $_ }",
        "Select-String -Path * -Pattern PASSWORD",
        "Select-String -Path .\\* -Pattern PASSWORD",
        "Get-Content *",
        "findstr /s /i PASSWORD *",
        "grep -rn PASSWORD .",
    ],
)
def test_powershell_que_toca_segredo_bloqueado(comando):
    assert fala_de_segredo(motivo("PowerShell", command=comando))


def test_ferramenta_grep_no_env_bloqueada():
    assert fala_de_segredo(motivo("Grep", pattern="DEV_", path=".env"))
    for glob in (".env*", "*", "**/*", "*.toml", "*.{py,toml}"):
        assert fala_de_segredo(motivo("Grep", pattern="DEV_", glob=glob)), glob


# --- uso normal liberado --------------------------------------------------------------------------


@pytest.mark.parametrize("ferramenta", ["Read", "Edit"])
def test_env_example_liberado(ferramenta):
    assert motivo(ferramenta, file_path=str(RAIZ / ".env.example")) is None


COMMIT_COM_HEREDOC = """git commit -m "$(cat <<'EOF'
fix(infra): bloqueia leitura do .env

Antes, git push --force e git push origin main eram só avisados; agora não passam.
EOF
)" && git status"""


@pytest.mark.parametrize(
    "comando",
    [
        "cat .env.example",
        "cat .streamlit/secrets.toml.example",
        "grep DEV_ .env.example",
        "ls -la .env",
        "ls -la | grep .env",
        "ls .env 2>/dev/null || echo nao existe",
        "test -f .env && echo existe",
        "if [ -f .env ]; then echo existe; fi",
        "[[ -f .env ]] && echo existe",
        'echo "preencha o .env"',
        "git check-ignore -v .env",
        "git rm --cached .env",
        "git ls-files | grep .env",
        "git grep -n '\\.env'",
        "grep -n '\\.env' .gitignore",
        'git commit -m "fix(infra): bloqueia o .env; libera o exemplo"',
        COMMIT_COM_HEREDOC,
        "gh pr create --title 'hooks' --body 'bloqueia o .env'",
        "grep -rn PASSWORD docs src",
        "grep -rnE 'T04|T03' docs agents.md",
        'grep -rn "foo\\|bar" docs 2>&1 | head',
        "cd docs && grep -rn PASSWORD .",
        "grep -rnE 'foo|bar' --include=*.py .",
        "grep -rn --exclude='.env*' --exclude-dir=.streamlit PASSWORD .",
        "git grep -n PASSWORD",
        "rg PASSWORD",
        "find . -name '*.py' | xargs grep PASSWORD",
        "find . -type f | xargs wc -l",
        ".venv/Scripts/python.exe -m pytest -q",
        "python -c 'import os; print(os.environ)'",
        "node -e 'console.log(process.env.HOME)'",
        "rm -f tmp.txt",
        "rm -r docs/img/velho",
    ],
)
def test_comando_comum_liberado(comando):
    assert motivo("Bash", command=comando) is None


@pytest.mark.parametrize(
    "comando",
    [
        "if (Test-Path .env) { 'existe' }",
        "Get-Content docs\\TAREFAS.md",
        "Get-ChildItem docs -Recurse | Select-String T04",
        "Get-ChildItem -Recurse -Include *.py | Select-String def",
        "Select-String -Path docs\\*.md -Pattern T04",
    ],
)
def test_powershell_comum_liberado(comando):
    assert motivo("PowerShell", command=comando) is None


def test_ferramenta_grep_liberada_fora_do_env():
    assert motivo("Grep", pattern=r"\.env", path="docs") is None
    assert motivo("Grep", pattern="PASSWORD") is None
    assert motivo("Grep", pattern="PASSWORD", glob="*.py") is None
    assert motivo("Grep", pattern="PASSWORD", glob="*", path="docs") is None


# --- push, rm e bronze ----------------------------------------------------------------------------


@pytest.mark.parametrize("ferramenta", ["Bash", "PowerShell"])
@pytest.mark.parametrize(
    ("comando", "trecho_do_motivo"),
    [
        ("git push origin main", "main"),
        ("git push -u origin main", "main"),
        ("git push origin HEAD:main", "main"),
        ("git push origin feat/x:refs/heads/main", "main"),
        ("git -C . push origin main", "main"),
        ("git push --all", "main"),
        ("cd docs && git push origin main 2>&1 | tail -3", "main"),
        ("bash -c 'git push origin main'", "main"),
        ("git push --force origin feat/x", "--force"),
        ("git push origin feat/x -f", "--force"),
        ("git push -uf origin feat/x", "--force"),
        ("git push origin +feat/x", "--force"),
        ("rm -rf docs", "rm -rf"),
        ("rm -Rf docs", "rm -rf"),
        ("rm -r -f docs", "rm -rf"),
        ("rm --recursive --force docs", "rm -rf"),
        ("find . -name x | xargs rm -rf", "rm -rf"),
        ('psql -c "delete from bronze.api_respostas"', "append-only"),
        ('psql -c "truncate only bronze.api_respostas"', "append-only"),
        ('psql -c "drop table if exists bronze.api_respostas"', "append-only"),
        ('psql -c "drop schema bronze cascade"', "append-only"),
        ('psql -c "update bronze.api_respostas set status_http = 200"', "append-only"),
        ('psql -c "delete from bronze.log_execucao"', "append-only"),
    ],
)
def test_acao_destrutiva_bloqueada(ferramenta, comando, trecho_do_motivo):
    assert trecho_do_motivo in (motivo(ferramenta, command=comando) or "")


@pytest.mark.parametrize(
    "ferramenta", ["mcp__claude_ai_Supabase__execute_sql", "mcp__supabase__apply_migration"]
)
@pytest.mark.parametrize(
    ("query", "bloqueia"),
    [
        ("delete from bronze.api_respostas where id = 1", True),
        ("DELETE FROM ONLY bronze.api_respostas", True),
        ('truncate table "bronze"."api_respostas"', True),
        ("truncate silver.dim_uf, bronze.api_respostas", True),
        ("select 1;\ndrop table if exists\n  bronze.log_execucao", True),
        ("drop schema if exists silver, bronze cascade", True),
        ("set search_path to bronze; truncate api_respostas", True),
        ("set search_path to bronze; delete from api_respostas", True),
        ("update bronze.api_respostas set status_http = 200", True),
        ('UPDATE ONLY "bronze"."api_respostas" SET status_http = 200', True),
        ("set search_path to bronze; update api_respostas set status_http = 200", True),
        # O log aceita update, para fechar o lote (spec §4.1), e mais nada.
        ("update bronze.log_execucao set status = 'sucesso', finalizado_em = now()", False),
        ('UPDATE ONLY "bronze"."log_execucao"\n  SET status = 1', False),
        ("set search_path to bronze; update log_execucao set status = 'erro'", False),
        ("delete from bronze.log_execucao", True),
        ("truncate bronze.log_execucao", True),
        ("update bronze.log_execucao_antigo set status = 'erro'", True),
        ("update bronze.log_execucao set status = 'erro'; update bronze.api_respostas set id = 1", True),
        ("update bronze.log_execucao set status = 'erro'; delete from bronze.log_execucao", True),
        # O upsert também altera a resposta guardada.
        ("insert into bronze.api_respostas (id) values (1) on conflict (id) do update set id = 2", True),
        ("insert into bronze.api_respostas (id) values (1) on conflict do nothing", False),
        ("insert into bronze.log_execucao (id) values (1) on conflict (id) do update set id = 2", False),
        (
            "insert into bronze.api_respostas (id) values (1) on conflict do nothing\n"
            "insert into silver.dim_uf (id) values (1) on conflict (id) do update set id = 2",
            False,
        ),
        ("alter table bronze.api_respostas drop column payload", True),
        ("alter table if exists only bronze.api_respostas rename to antiga", True),
        ("alter table bronze.api_respostas add column if not exists obs text", False),
        ("merge into bronze.api_respostas a using x on true when matched then delete", True),
        ("truncate silver.dim_uf, only bronze.api_respostas", True),
        ("insert into bronze.api_respostas (fonte) values ('IBGE')", False),
        ("create table if not exists bronze.api_respostas (id bigint)", False),
        ("select count(*) from bronze.api_respostas", False),
        ("delete from silver.fato_indicador_macro where bronze_id = 3", False),
        ("truncate gold.ranking_expansao; select * from bronze.api_respostas", False),
        ("drop table if exists gold.teste", False),
    ],
)
def test_mcp_do_supabase_nao_destroi_a_bronze(ferramenta, query, bloqueia):
    resultado = motivo(ferramenta, project_id="qualquer", query=query)
    assert ("append-only" in (resultado or "")) is bloqueia


def no_workflow(**parametros) -> list[dict]:
    """As duas formas de mandar um nó pelo MCP do n8n: o código inteiro ou uma lista de mudanças."""
    return [
        {"code": f"const no = node({{ config: {{ parameters: {json.dumps(parametros)} }} }});"},
        {"workflowId": "1", "operations": [{"type": "addNode", "node": {"parameters": parametros}}]},
    ]


@pytest.mark.parametrize(
    ("sql", "bloqueia"),
    [
        ("delete from bronze.api_respostas", True),
        ("update bronze.api_respostas set fonte = 'X'", True),
        ("select 1;\ntruncate\n  bronze.api_respostas", True),
        ('drop table "bronze"."log_execucao"', True),
        ("update bronze.log_execucao set status = 'sucesso' where lote_id = $1::uuid", False),
        ("insert into bronze.api_respostas (fonte) values ($1) on conflict do nothing", False),
        ("select * from gold.fn_carregar_gold()", False),
    ],
)
def test_mcp_do_n8n_nao_destroi_a_bronze(sql, bloqueia):
    for entrada in no_workflow(operation="executeQuery", query=sql):
        for servidor in ("n8n-mcp", "claude_ai_n8n"):  # o local e, no D5, o n8n Cloud
            resultado = motivo(f"mcp__{servidor}__update_workflow", **entrada)
            assert ("append-only" in (resultado or "")) is bloqueia


@pytest.mark.parametrize(
    ("operacao", "schema", "bloqueia"),
    [
        ("deleteTable", "bronze", True),
        ("delete", "bronze", True),  # nó Supabase
        ("update", "bronze", True),
        ("upsert", "bronze", True),
        ("insert", "bronze", False),
        ("select", "bronze", False),
        ("deleteTable", "silver", False),
    ],
)
def test_no_postgres_do_n8n_sem_sql_tambem_e_conferido(operacao, schema, bloqueia):
    """O nó Postgres apaga e altera sem SQL: basta escolher a operação e a tabela."""
    for entrada in no_workflow(operation=operacao, schema={"value": schema}, table={"value": "x"}):
        resultado = motivo("mcp__n8n-mcp__create_workflow_from_code", **entrada)
        assert ("append-only" in (resultado or "")) is bloqueia


@pytest.mark.parametrize(
    "ferramenta",
    [
        "mcp__claude_ai_Supabase__execute_sql",
        "mcp__claude_ai_Supabase__apply_migration",
        "mcp__n8n-mcp__create_workflow_from_code",
        "mcp__n8n-mcp__update_workflow",
        "mcp__n8n-mcp__execute_workflow",
        "mcp__claude_ai_n8n__update_workflow",
    ],
)
def test_settings_passa_os_mcps_pelo_proteger(ferramenta):
    ganchos = json.loads((RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    comandos = [
        gancho["command"]
        for grupo in ganchos["PreToolUse"]
        if re.fullmatch(grupo["matcher"], ferramenta)
        for gancho in grupo["hooks"]
    ]
    assert len(comandos) == 1 and comandos[0].endswith("proteger.py")


def test_remove_item_recursivo_bloqueado():
    assert "Remove-Item" in motivo("PowerShell", command="Remove-Item docs -Recurse -Force")


@pytest.mark.parametrize("comando", ["git push", "git push origin", "git push -u origin HEAD"])
def test_push_sem_destino_segue_a_branch_atual(monkeypatch, comando):
    monkeypatch.setattr(proteger, "branch_atual", lambda _: "main")
    assert "main" in motivo("Bash", command=comando)
    monkeypatch.setattr(proteger, "branch_atual", lambda _: "feat/x")
    assert motivo("Bash", command=comando) is None


@pytest.mark.parametrize(
    "comando",
    [
        "git push -u origin feat/radar-v1.2",
        "git push origin feat/main-menu",
        "git push -u origin feat/x && gh pr create --base main --fill",
        "git push origin feat/x && git checkout main",
        "git push origin feat/x && rm -f tmp.txt",
        "git log origin/main",
        'psql -c "select count(*) from bronze.api_respostas"',
    ],
)
def test_fluxo_de_branch_e_pr_liberado(comando):
    assert motivo("Bash", command=comando) is None


# --- o script inteiro, como processo --------------------------------------------------------------


def evento(ferramenta: str, **entrada) -> bytes:
    dados = {"tool_name": ferramenta, "tool_input": entrada, "cwd": str(RAIZ)}
    return json.dumps(dados, ensure_ascii=False).encode("utf-8")


def rodar_proteger(dados: bytes) -> subprocess.CompletedProcess:
    # -X utf8=0: reproduz o Windows padrão, em que a entrada em texto seria lida como cp1252.
    comando = [sys.executable, "-X", "utf8=0", str(HOOKS / "proteger.py")]
    return subprocess.run(comando, input=dados, capture_output=True, check=False)


def test_entrada_invalida_bloqueada():
    resultado = rodar_proteger(b"isto nao e json")
    assert resultado.returncode == BLOQUEADO
    assert b"bloqueando" in resultado.stderr


def test_acento_no_comando_nao_atrapalha():
    bloqueado = rodar_proteger(evento("Bash", command="echo ÍNDICE && cat .env"))
    assert bloqueado.returncode == BLOQUEADO
    assert bloqueado.stderr.startswith(b"Bloqueado")
    assert rodar_proteger(evento("Bash", command="echo ÍNDICE")).returncode == LIBERADO


# --- launcher -------------------------------------------------------------------------------------


def achar_bash() -> str | None:
    """No Windows, usa o bash do Git: o primeiro do PATH pode ser o do WSL, que não enxerga a .venv."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    if git is None:
        return None
    destino = subprocess.run([git, "--exec-path"], capture_output=True, text=True, check=True).stdout.strip()
    for pasta in Path(destino).parents:
        if (pasta / "bin" / "bash.exe").exists():
            return str(pasta / "bin" / "bash.exe")
    return None


BASH = achar_bash()
precisa_bash = pytest.mark.skipif(BASH is None, reason="bash não encontrado")

REAL = Path(sys.executable).as_posix()
PYTHON_REAL = f'exec "{REAL}" "$@"'
# O atalho da Microsoft Store responde isto quando recebe argumentos.
ATALHO_DA_STORE = "echo 'Python was not found' >&2; exit 49"
# No teste do launcher (-c), finge ser o 3.9; para o resto, é o Python de verdade.
PYTHON_ANTIGO = (
    f'if [ "$1" = -c ]; then exec "{REAL}" -c '
    f'"import sys; sys.version_info = (3, 9, 0); exec(sys.argv[1])" "$2"; fi; {PYTHON_REAL}'
)
# Engole a entrada padrão no teste do launcher: se ela não vier de /dev/null, o evento se perde.
PYTHON_GULOSO = f'if [ "$1" = -c ]; then while read -r _; do :; done; fi; {PYTHON_REAL}'


def criar_comando(caminho: Path, corpo: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(f"#!/bin/sh\n{corpo}\n", encoding="utf-8", newline="\n")
    caminho.chmod(0o755)


@pytest.fixture
def projeto(tmp_path):
    """Projeto falso com o launcher e um PATH vazio, onde cada teste põe os Pythons que quiser."""
    hooks = tmp_path / "projeto com espaco" / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    shutil.copy(HOOKS / "rodar.sh", hooks / "rodar.sh")
    for nome in ("proteger.py", "pos_edicao.py"):
        (hooks / nome).write_text("import sys\nprint('recebi', sys.stdin.read())\n", encoding="utf-8")
    (tmp_path / "bin").mkdir()
    return tmp_path


def rodar_launcher(projeto: Path, script: str, **ambiente) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("RADAR_PYTHON", "PATH")}
    env["PATH"] = str(projeto / "bin")
    env.update(ambiente)
    launcher = (projeto / "projeto com espaco" / ".claude" / "hooks" / "rodar.sh").as_posix()
    return subprocess.run(
        [BASH, launcher, script], input=b'{"evento": 1}\n', capture_output=True, env=env, check=False
    )


@precisa_bash
def test_launcher_sem_python_bloqueia_so_o_proteger(projeto):
    resultado = rodar_launcher(projeto, "proteger.py")
    assert resultado.returncode == BLOQUEADO
    assert b"RADAR_PYTHON" in resultado.stderr
    assert rodar_launcher(projeto, "pos_edicao.py").returncode == LIBERADO


@precisa_bash
@pytest.mark.parametrize("falso", [ATALHO_DA_STORE, PYTHON_ANTIGO], ids=["atalho-da-store", "python-3.9"])
def test_launcher_ignora_python_que_nao_serve(projeto, falso):
    for nome in ("py", "python3"):
        criar_comando(projeto / "bin" / nome, falso)
    resultado = rodar_launcher(projeto, "proteger.py")
    assert resultado.returncode == BLOQUEADO
    assert b"nenhum Python" in resultado.stderr

    criar_comando(projeto / "bin" / "python", PYTHON_REAL)
    assert rodar_launcher(projeto, "proteger.py").returncode == LIBERADO


@precisa_bash
def test_launcher_entrega_o_evento_inteiro(projeto):
    criar_comando(projeto / "bin" / "python", PYTHON_GULOSO)
    assert b'recebi {"evento": 1}' in rodar_launcher(projeto, "proteger.py").stdout


@precisa_bash
def test_launcher_prefere_radar_python_e_depois_a_venv(projeto):
    criar_comando(projeto / "bin" / "python", f"echo do-path; {PYTHON_REAL}")
    venv = projeto / "projeto com espaco" / ".venv" / "bin" / "python"
    criar_comando(venv, f"echo da-venv; {PYTHON_REAL}")
    criar_comando(projeto / "meu-python", f"echo do-radar; {PYTHON_REAL}")

    da_maquina = (projeto / "meu-python").as_posix()
    assert b"do-radar" in rodar_launcher(projeto, "proteger.py", RADAR_PYTHON=da_maquina).stdout
    assert b"da-venv" in rodar_launcher(projeto, "proteger.py").stdout
    # Caminho que não existe mais não pode travar a sessão.
    assert b"da-venv" in rodar_launcher(projeto, "proteger.py", RADAR_PYTHON="C:/nao/existe.exe").stdout


@precisa_bash
def test_launcher_bloqueia_se_o_proteger_quebrar(projeto):
    criar_comando(projeto / "bin" / "python", PYTHON_REAL)
    hooks = projeto / "projeto com espaco" / ".claude" / "hooks"
    (hooks / "proteger.py").write_text("raise RuntimeError('quebrou')\n", encoding="utf-8")
    resultado = rodar_launcher(projeto, "proteger.py")
    assert resultado.returncode == BLOQUEADO
    assert b"quebrou" in resultado.stderr


@precisa_bash
def test_comando_do_settings_bloqueia_env_de_ponta_a_ponta():
    """Roda o comando exatamente como está no settings.json."""
    ganchos = json.loads((RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    comando = ganchos["PreToolUse"][0]["hooks"][0]["command"]
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(RAIZ)}

    def rodar(dados: bytes) -> subprocess.CompletedProcess:
        return subprocess.run([BASH, "-c", comando], input=dados, capture_output=True, env=env, check=False)

    bloqueado = rodar(evento("Read", file_path=".env"))
    assert bloqueado.returncode == BLOQUEADO
    assert "não lê" in bloqueado.stderr.decode("utf-8")
    assert rodar(evento("Read", file_path=".env.example")).returncode == LIBERADO


def test_settings_sem_caminho_de_maquina_e_com_todas_as_ferramentas():
    texto = (RAIZ / ".claude" / "settings.json").read_text(encoding="utf-8")
    assert "Users" not in texto and "python.exe" not in texto
    ferramentas = json.loads(texto)["hooks"]["PreToolUse"][0]["matcher"].split("|")
    assert {"Read", "Edit", "Write", "Grep", "Bash", "PowerShell"} <= set(ferramentas)


def test_launcher_tem_fim_de_linha_lf():
    assert b"\r" not in (HOOKS / "rodar.sh").read_bytes()


# --- pos_edicao -----------------------------------------------------------------------------------


@pytest.mark.parametrize("relativo", [".venv/Scripts/ruff.exe", ".venv/bin/ruff"])
def test_pos_edicao_usa_o_ruff_da_venv(tmp_path, monkeypatch, relativo):
    pos_edicao = carregar("pos_edicao")
    monkeypatch.setattr(pos_edicao.shutil, "which", lambda _: "ruff-do-path")
    assert pos_edicao.achar_ruff(tmp_path) == "ruff-do-path"
    ruff = tmp_path / relativo
    ruff.parent.mkdir(parents=True)
    ruff.touch()
    assert pos_edicao.achar_ruff(tmp_path) == str(ruff)


def test_pos_edicao_nao_formata_fora_do_projeto(tmp_path):
    fora = tmp_path / "fora.py"
    fora.write_text("x   =  1\n", encoding="utf-8")
    entrada = json.dumps({"tool_input": {"file_path": str(fora)}}).encode("utf-8")
    subprocess.run([sys.executable, str(HOOKS / "pos_edicao.py")], input=entrada, check=True)
    assert fora.read_text(encoding="utf-8") == "x   =  1\n"
