import os

from confluent_kafka import Consumer

from consumer.db import connect, init_schema, insert_rows
from consumer.mapping import TABLES, to_row

BATCH_SIZE = 100
BATCH_TIMEOUT_S = 1.0


def process_batch(consumer, conn) -> int:
    messages = consumer.consume(num_messages=BATCH_SIZE, timeout=BATCH_TIMEOUT_S)
    rows = []
    for msg in messages:
        if msg.error():
            raise RuntimeError(msg.error())
        rows.append(to_row(msg.topic(), msg.partition(), msg.offset(), msg.value()))
    if rows:
        insert_rows(conn, rows)
        consumer.commit(asynchronous=False)
    return len(rows)


def main() -> None:
    consumer = Consumer(
        {
            "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
            "group.id": "raw-writer",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe(list(TABLES))

    conn = connect()
    init_schema(conn)

    try:
        while True:
            written = process_batch(consumer, conn)
            if written:
                print(f"{written} messages écrits")
    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()
        conn.close()


if __name__ == "__main__":
    main()
