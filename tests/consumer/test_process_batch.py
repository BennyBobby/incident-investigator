import pytest

from consumer.db import connect, init_schema
from consumer.main import process_batch

pytestmark = pytest.mark.integration

TEST_PARTITION = 999


class FakeMessage:
    def __init__(self, topic, offset, value):
        self._topic = topic
        self._offset = offset
        self._value = value

    def error(self):
        return None

    def topic(self):
        return self._topic

    def partition(self):
        return TEST_PARTITION

    def offset(self):
        return self._offset

    def value(self):
        return self._value


class FakeConsumer:
    def __init__(self, messages):
        self.messages = messages
        self.commits = 0

    def consume(self, num_messages, timeout):
        return self.messages

    def commit(self, asynchronous):
        self.commits += 1


def make_batch():
    return [
        FakeMessage("orders", 0, b'{"order_id": "o1"}'),
        FakeMessage("orders", 1, b'{"order_id": "o2"}'),
        FakeMessage("payments", 0, b'{"order_id": "o1", "status": "failed"}'),
    ]


@pytest.fixture
def conn():
    connection = connect()
    init_schema(connection)
    yield connection
    for table in ("orders", "payments", "clicks"):
        connection.execute(f"DELETE FROM raw.{table} WHERE kafka_partition = {TEST_PARTITION}")
    connection.commit()
    connection.close()


def count(conn, table):
    cur = conn.execute(
        f"SELECT count(*) FROM raw.{table} WHERE kafka_partition = %s",
        (TEST_PARTITION,),
    )
    return cur.fetchone()[0]


def test_batch_is_written_and_committed(conn):
    consumer = FakeConsumer(make_batch())

    assert process_batch(consumer, conn) == 3

    assert count(conn, "orders") == 2
    assert count(conn, "payments") == 1
    assert consumer.commits == 1


def test_payload_is_stored_as_jsonb(conn):
    process_batch(FakeConsumer(make_batch()), conn)

    cur = conn.execute(
        "SELECT payload->>'status' FROM raw.payments WHERE kafka_partition = %s",
        (TEST_PARTITION,),
    )
    assert cur.fetchone()[0] == "failed"


def test_replaying_the_same_batch_creates_no_duplicates(conn):
    process_batch(FakeConsumer(make_batch()), conn)
    process_batch(FakeConsumer(make_batch()), conn)

    assert count(conn, "orders") == 2
    assert count(conn, "payments") == 1


def test_empty_batch_writes_and_commits_nothing(conn):
    consumer = FakeConsumer([])

    assert process_batch(consumer, conn) == 0
    assert consumer.commits == 0
