import pytest

from consumer.mapping import RawRow, to_row


def test_valid_message_becomes_a_row():
    row = to_row("payments", 1, 42, b'{"status": "failed"}')
    assert row == RawRow("raw.payments", 1, 42, '{"status": "failed"}')


@pytest.mark.parametrize(
    ("topic", "table"),
    [("orders", "raw.orders"), ("payments", "raw.payments"), ("clicks", "raw.clicks")],
)
def test_each_topic_goes_to_its_table(topic, table):
    assert to_row(topic, 0, 0, b"{}").table == table


def test_payload_is_kept_as_received():
    raw = b'{"amount_cents":  5300}'
    assert to_row("payments", 0, 0, raw).payload == '{"amount_cents":  5300}'


def test_unknown_topic_raises():
    with pytest.raises(ValueError, match="Topic inconnu"):
        to_row("alerts", 0, 0, b"{}")


def test_invalid_json_raises():
    with pytest.raises(ValueError):
        to_row("orders", 0, 0, b"pas du json")
