import json
from dataclasses import dataclass

TABLES = {
    "orders": "raw.orders",
    "payments": "raw.payments",
    "clicks": "raw.clicks",
}


@dataclass(frozen=True)
class RawRow:
    table: str
    kafka_partition: int
    kafka_offset: int
    payload: str


def to_row(topic: str, partition: int, offset: int, value: bytes) -> RawRow:
    if topic not in TABLES:
        raise ValueError(f"Topic inconnu : {topic}")
    json.loads(value)
    return RawRow(TABLES[topic], partition, offset, value.decode("utf-8"))
