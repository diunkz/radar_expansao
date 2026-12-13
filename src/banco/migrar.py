"""Aplica as migrations no alvo escolhido (docs/AMBIENTES.md §2).

    python -m src.banco.migrar [--alvo dev|oficial] [--status] [--forcar-repetiveis] [--confirmar-oficial]

V… (versionadas): aplicadas uma vez por banco, em ordem; se uma já aplicada mudou, para com erro.
R… (repetíveis): views, funções, cargas fixas e permissões; reaplicadas quando o conteúdo muda.
Cada arquivo e o seu registro em meta.migracoes entram na mesma transação.
"""

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import Engine

from src.comum import config, db
from src.comum.cli import executar_cli

PASTA_SQL = Path(__file__).resolve().parent / "sql"
NOME_VALIDO = re.compile(r"([VR])(\d+)__\w+\.sql")

CRIAR_CONTROLE = """
create schema if not exists meta;
create table if not exists meta.migracoes (
  arquivo      text        primary key,
  tipo         char(1)     not null check (tipo in ('V','R')),
  checksum     text        not null,
  aplicado_em  timestamptz not null default now(),
  aplicado_por text        not null default current_user
);
"""
REGISTRAR = """
insert into meta.migracoes (arquivo, tipo, checksum) values (:arquivo, :tipo, :checksum)
on conflict (arquivo) do update
set checksum = excluded.checksum, aplicado_em = now(), aplicado_por = current_user
"""


@dataclass(frozen=True)
class Migration:
    arquivo: str
    tipo: str  # V ou R
    sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql.encode("utf-8")).hexdigest()


def listar_migrations(pasta: Path = PASTA_SQL) -> list[Migration]:
    """Lê os .sql na ordem de aplicação: todas as V por número, depois as R por número."""
    achadas: dict[tuple[bool, int], Migration] = {}
    for subpasta, tipo_esperado in (("migracoes", "V"), ("repetiveis", "R")):
        for caminho in sorted((pasta / subpasta).glob("*.sql")):
            nome = NOME_VALIDO.fullmatch(caminho.name)
            if nome is None or nome[1] != tipo_esperado:
                raise config.ErroConfiguracao(
                    f"{subpasta}/{caminho.name}: use o nome {tipo_esperado}NNN__assunto.sql (agents.md §6)."
                )
            ordem = (tipo_esperado == "R", int(nome[2]))
            if ordem in achadas:
                raise config.ErroConfiguracao(
                    f"{caminho.name} e {achadas[ordem].arquivo} têm o mesmo número. Renumere a mais nova."
                )
            # read_text troca CRLF por LF: o checksum é o mesmo no Windows e no Linux.
            achadas[ordem] = Migration(caminho.name, tipo_esperado, caminho.read_text(encoding="utf-8"))
    return [achadas[ordem] for ordem in sorted(achadas)]


def situacao(migration: Migration, aplicadas: dict[str, str]) -> str:
    """'aplicada', 'pendente' ou 'mudou', comparando com os checksums registrados no banco."""
    if migration.arquivo not in aplicadas:
        return "pendente"
    return "aplicada" if aplicadas[migration.arquivo] == migration.checksum else "mudou"


def conferir_versionadas(migrations: list[Migration], aplicadas: dict[str, str]) -> None:
    """Para se uma V já aplicada foi editada ou sumiu da pasta: o banco e o Git não bateriam mais."""
    editadas = [m.arquivo for m in migrations if m.tipo == "V" and situacao(m, aplicadas) == "mudou"]
    if editadas:
        raise config.ErroConfiguracao(
            f"Checksum diferente: {', '.join(editadas)} mudou depois de aplicada. "
            "Desfaça a edição e crie uma V nova com a mudança (agents.md §4)."
        )
    sumiram = {a for a in aplicadas if a.startswith("V")} - {m.arquivo for m in migrations}
    if sumiram:
        raise config.ErroConfiguracao(
            f"O banco tem migrations que não estão na pasta: {', '.join(sorted(sumiram))}. "
            "Atualize a sua branch antes de migrar."
        )


def planejar(
    migrations: list[Migration], aplicadas: dict[str, str], forcar_repetiveis: bool = False
) -> list[Migration]:
    """Escolhe o que aplicar agora, sem tocar no banco."""
    conferir_versionadas(migrations, aplicadas)
    return [
        m for m in migrations if situacao(m, aplicadas) != "aplicada" or (forcar_repetiveis and m.tipo == "R")
    ]


def ler_aplicadas(engine: Engine) -> dict[str, str]:
    """Devolve {arquivo: checksum} do banco; vazio se ele nunca foi migrado. Só lê."""
    if db.executar_sql(engine, "select to_regclass('meta.migracoes') as tabela")[0]["tabela"] is None:
        return {}
    linhas = db.executar_sql(engine, "select arquivo, checksum from meta.migracoes")
    return {linha["arquivo"]: linha["checksum"] for linha in linhas}


def aplicar(engine: Engine, migration: Migration) -> None:
    """Aplica o arquivo e registra na mesma transação: ou entram os dois, ou nenhum."""
    with engine.begin() as conexao:
        db.executar_script(conexao, migration.sql)
        db.executar_sql(
            conexao,
            REGISTRAR,
            {"arquivo": migration.arquivo, "tipo": migration.tipo, "checksum": migration.checksum},
        )


def mostrar_status(migrations: list[Migration], aplicadas: dict[str, str]) -> None:
    for migration in migrations:
        print(f"  {situacao(migration, aplicadas):<9} {migration.arquivo}")
    conferir_versionadas(migrations, aplicadas)
    pendentes = len(planejar(migrations, aplicadas))
    print(f"Falta aplicar: {pendentes}." if pendentes else "Tudo aplicado, nada pendente.")


def migrar(opcoes: argparse.Namespace) -> None:
    alvo = config.obter_alvo(opcoes.alvo)
    print(config.descrever_alvo(alvo))
    if not opcoes.status:
        db.exigir_confirmacao(alvo, opcoes.confirmar_oficial)

    migrations = listar_migrations(opcoes.pasta)
    engine = db.criar_engine(alvo)
    aplicadas = ler_aplicadas(engine)
    if opcoes.status:
        mostrar_status(migrations, aplicadas)
        return

    pendentes = planejar(migrations, aplicadas, opcoes.forcar_repetiveis)
    if not pendentes:
        print("Nada a aplicar: o banco já está em dia.")
        return
    with engine.begin() as conexao:
        db.executar_script(conexao, CRIAR_CONTROLE)
    for migration in pendentes:
        print(f"  aplicando {migration.arquivo}")
        aplicar(engine, migration)
    print(f"Aplicadas: {len(pendentes)}.")


def main(argumentos: list[str] | None = None) -> int:
    leitor = argparse.ArgumentParser(description="Aplica as migrations no banco do alvo escolhido.")
    leitor.add_argument("--alvo", choices=config.ALVOS, help="padrão: SUPABASE_ALVO do .env, senão dev")
    leitor.add_argument("--status", action="store_true", help="só mostra o que falta; não grava nada")
    leitor.add_argument("--forcar-repetiveis", action="store_true", help="reaplica todas as R…")
    leitor.add_argument("--confirmar-oficial", action="store_true", help="obrigatório para gravar no oficial")
    leitor.add_argument("--pasta", type=Path, default=PASTA_SQL, help="pasta dos .sql (para testes)")
    opcoes = leitor.parse_args(argumentos)
    return executar_cli(lambda: migrar(opcoes))


if __name__ == "__main__":
    sys.exit(main())
