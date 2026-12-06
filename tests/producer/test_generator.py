from datetime import UTC, datetime

from producer.faults import Fault, FaultKind
from producer.generator import LATE_BY, EventGenerator

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def payments(gen: EventGenerator, elapsed_s: float, n: int = 500) -> list[dict]:
    return [e.value for _ in range(n) for e in gen.tick(elapsed_s, NOW) if e.topic == "payments"]


def failure_rate(payment_list: list[dict]) -> float:
    return sum(p["status"] == "failed" for p in payment_list) / len(payment_list)


def test_same_seed_gives_same_events():
    assert EventGenerator(seed=1).tick(0, NOW) == EventGenerator(seed=1).tick(0, NOW)


def test_tick_emits_orders_payments_and_clicks():
    topics = {e.topic for e in EventGenerator(seed=1).tick(0, NOW)}
    assert topics == {"orders", "payments", "clicks"}


def test_order_and_payment_share_the_same_key():
    events = EventGenerator(seed=1).tick(0, NOW)
    order = next(e for e in events if e.topic == "orders")
    payment = next(e for e in events if e.topic == "payments")
    assert order.key == payment.key == order.value["order_id"]


def test_failure_spike_only_inside_window():
    fault = Fault(FaultKind.PAYMENT_FAILURES, start_s=10, duration_s=10)
    gen = EventGenerator(seed=1, faults=[fault])
    assert failure_rate(payments(gen, elapsed_s=0)) < 0.10
    assert failure_rate(payments(gen, elapsed_s=15)) > 0.40
    assert failure_rate(payments(gen, elapsed_s=25)) < 0.10


def test_schema_drift_renames_amount():
    gen = EventGenerator(seed=1, faults=[Fault(FaultKind.SCHEMA_DRIFT, 0, 10)])
    payment = payments(gen, elapsed_s=5, n=1)[0]
    assert "amount" not in payment
    assert isinstance(payment["amount_cents"], int)


def test_no_schema_drift_outside_window():
    gen = EventGenerator(seed=1, faults=[Fault(FaultKind.SCHEMA_DRIFT, 0, 10)])
    payment = payments(gen, elapsed_s=20, n=1)[0]
    assert "amount" in payment
    assert "amount_cents" not in payment


def test_late_events_shift_event_time():
    gen = EventGenerator(seed=1, faults=[Fault(FaultKind.LATE_EVENTS, 0, 10)])
    event = gen.tick(5, NOW)[0]
    assert event.value["event_time"] == (NOW - LATE_BY).isoformat()
