import os
from dataclasses import dataclass

import psycopg

from agents.sql_guard import UnsafeQueryError, validate_select

MAX_ROWS = 100
TIMEOUT_MS = 5000
MAX_CELL_CHARS = 200


def connect_readonly(timeout_ms: int = TIMEOUT_MS) -> psycopg.Connection:
    conn = psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=os.environ.get("POSTGRES_PORT", "5432"),
        user=os.environ["AGENT_DB_USER"],
        password=os.environ["AGENT_DB_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        options=f"-c statement_timeout={timeout_ms}",
    )
    conn.read_only = True
    return conn


def _clip(value) -> str:
    text = "NULL" if value is None else str(value)
    if len(text) > MAX_CELL_CHARS:
        return text[:MAX_CELL_CHARS] + "…"
    return text


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[tuple]
    truncated: bool

    def to_text(self) -> str:
        lines = [" | ".join(self.columns)]
        lines += [" | ".join(_clip(value) for value in row) for row in self.rows]
        if not self.rows:
            lines.append("(aucune ligne)")
        if self.truncated:
            lines.append(f"... résultat tronqué à {len(self.rows)} lignes")
        return "\n".join(lines)


def run_query(conn: psycopg.Connection, sql: str, max_rows: int = MAX_ROWS) -> QueryResult:
    query = validate_select(sql)
    try:
        with conn.cursor() as cur:
            cur.execute(f"select * from ({query}) as q limit %s", (max_rows + 1,))
            columns = [column.name for column in cur.description]
            rows = cur.fetchall()
    finally:
        conn.rollback()
    return QueryResult(columns, rows[:max_rows], truncated=len(rows) > max_rows)


def query_database(conn: psycopg.Connection, sql: str, max_rows: int = MAX_ROWS) -> str:
    """Point d'entrée pour l'agent : renvoie toujours du texte, y compris en cas d'erreur."""
    try:
        return run_query(conn, sql, max_rows).to_text()
    except UnsafeQueryError as exc:
        return f"Requête refusée : {exc}"
    except psycopg.Error as exc:
        return f"Erreur SQL : {exc}"
