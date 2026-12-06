import os
from collections import defaultdict
from pathlib import Path

import psycopg

from consumer.mapping import RawRow

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
    )


def init_schema(conn: psycopg.Connection) -> None:
    conn.execute(SCHEMA_FILE.read_text())
    conn.commit()


def insert_rows(conn: psycopg.Connection, rows: list[RawRow]) -> None:
    by_table = defaultdict(list)
    for row in rows:
        by_table[row.table].append((row.kafka_partition, row.kafka_offset, row.payload))

    with conn.cursor() as cur:
        for table, params in by_table.items():
            cur.executemany(
                f"INSERT INTO {table} (kafka_partition, kafka_offset, payload) "
                "VALUES (%s, %s, %s::jsonb) ON CONFLICT DO NOTHING",
                params,
            )
    conn.commit()
