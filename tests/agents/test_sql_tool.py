import psycopg
import pytest

from agents.sql_tool import connect_readonly, query_database, run_query

pytestmark = pytest.mark.integration


@pytest.fixture
def conn():
    connection = connect_readonly()
    yield connection
    connection.close()


def test_returns_columns_and_rows(conn):
    result = run_query(conn, "select 1 as one, 'a' as letter")

    assert result.columns == ["one", "letter"]
    assert result.rows == [(1, "a")]
    assert not result.truncated


def test_caps_rows_and_flags_truncation(conn):
    result = run_query(conn, "select * from generate_series(1, 500)", max_rows=10)

    assert len(result.rows) == 10
    assert result.truncated


def test_exact_limit_is_not_truncated(conn):
    result = run_query(conn, "select * from generate_series(1, 10)", max_rows=10)

    assert len(result.rows) == 10
    assert not result.truncated


def test_unsafe_query_is_reported_as_text(conn):
    assert query_database(conn, "drop table raw.orders").startswith("Requête refusée")


def test_sql_error_is_reported_and_connection_stays_usable(conn):
    assert query_database(conn, "select * from table_inexistante").startswith("Erreur SQL")
    assert "1" in query_database(conn, "select 1")


def test_slow_query_is_cancelled():
    conn = connect_readonly(timeout_ms=200)
    try:
        text = query_database(conn, "select count(*) from generate_series(1, 100000000000)")
    finally:
        conn.close()

    assert text.startswith("Erreur SQL")


def test_database_refuses_writes_even_without_the_guard(conn):
    with pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
        conn.execute("create temp table t (x int)")
