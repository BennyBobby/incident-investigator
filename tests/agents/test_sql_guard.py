import pytest

from agents.sql_guard import UnsafeQueryError, validate_select


@pytest.mark.parametrize(
    "sql",
    [
        "select 1",
        "SELECT * FROM analytics.metrics_orders_per_minute ORDER BY minute DESC LIMIT 10;",
        "with a as (select 1 as x) select * from a",
        "select count(*) from raw.payments where payload->>'status' = 'failed'",
        "select payload->>'created_at' from raw.orders",
        "select\n  count(*)\nfrom raw.orders",
    ],
)
def test_accepts_plain_selects(sql):
    assert validate_select(sql)


def test_returns_cleaned_query():
    assert validate_select("  select 1 ;  ") == "select 1"


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        "drop table raw.orders",
        "delete from raw.orders",
        "insert into raw.orders values (1)",
        "select 1; drop table raw.orders",
        "SELECT 1; SELECT 2",
        "select * into new_table from raw.orders",
        "with d as (delete from raw.orders returning *) select * from d",
        "select 1 -- commentaire",
        "select /* x */ 1",
        "select $$x$$",
        "select pg_sleep(100)",
        "select * from raw.orders for update",
        "explain analyze select 1",
        "select set_config('default_transaction_read_only', 'off', false)",
        "SeLeCt 1; DrOp table x",
    ],
)
def test_rejects_unsafe_queries(sql):
    with pytest.raises(UnsafeQueryError):
        validate_select(sql)
