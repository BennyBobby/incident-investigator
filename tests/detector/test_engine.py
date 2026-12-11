from datetime import UTC, datetime, timedelta

from detector.alert import Alert, Severity
from detector.engine import AlertTracker, detect
from detector.rules import OrdersMinute, PaymentsMinute

T0 = datetime(2026, 12, 6, 20, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 6, 20, 30, tzinfo=UTC)


def minute(i: int) -> datetime:
    return T0 + timedelta(minutes=i)


def orders(counts: list[int]) -> list[OrdersMinute]:
    return [OrdersMinute(minute(i), c) for i, c in enumerate(counts)]


def payments(rates: list[float]) -> list[PaymentsMinute]:
    return [PaymentsMinute(minute(i), 50, r, 0) for i, r in enumerate(rates)]


def make_alert(rule: str) -> Alert:
    return Alert(
        rule=rule,
        metric="m",
        minute=T0,
        observed=1.0,
        threshold=0.5,
        severity=Severity.WARNING,
        message="test",
        detected_at=NOW,
    )


def test_detect_nothing_without_data():
    assert detect([], [], [], NOW) == []


def test_detect_only_looks_at_latest_minute():
    assert detect([], payments([0.5, 0.5, 0.03]), [], NOW) == []


def test_detect_failure_rate_on_latest_minute():
    alerts = detect([], payments([0.03, 0.03, 0.4]), [], NOW)

    assert [a.rule for a in alerts] == ["payment_failure_rate_high"]
    assert alerts[0].minute == minute(2)


def test_detect_order_drop_against_previous_minutes():
    alerts = detect(orders([10] * 10 + [1]), [], [], NOW)

    assert [a.rule for a in alerts] == ["order_volume_drop"]


def test_tracker_publishes_once_while_rule_stays_open():
    tracker = AlertTracker()
    first = make_alert("r1")

    assert tracker.new_alerts([first]) == [first]
    assert tracker.new_alerts([make_alert("r1")]) == []


def test_tracker_reopens_after_rule_clears():
    tracker = AlertTracker()
    tracker.new_alerts([make_alert("r1")])
    tracker.new_alerts([])

    assert len(tracker.new_alerts([make_alert("r1")])) == 1


def test_tracker_handles_rules_independently():
    tracker = AlertTracker()
    tracker.new_alerts([make_alert("r1")])

    fresh = tracker.new_alerts([make_alert("r1"), make_alert("r2")])

    assert [a.rule for a in fresh] == ["r2"]
