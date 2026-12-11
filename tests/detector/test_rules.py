from datetime import UTC, datetime

import pytest

from detector.alert import Severity
from detector.rules import (
    LagMinute,
    OrdersMinute,
    PaymentsMinute,
    check_failure_rate,
    check_ingestion_lag,
    check_order_volume,
    check_schema_drift,
)

MINUTE = datetime(2026, 12, 6, 20, 25, tzinfo=UTC)
NOW = datetime(2026, 12, 6, 20, 27, tzinfo=UTC)


def payments(count=50, rate=0.03, drift=0) -> PaymentsMinute:
    return PaymentsMinute(MINUTE, count, rate, drift)


@pytest.mark.parametrize(
    ("count", "rate"),
    [(50, 0.03), (50, 0.15), (50, None), (5, 0.8)],
    ids=["normal", "at_threshold", "no_rate", "too_few_payments"],
)
def test_failure_rate_no_alert(count, rate):
    assert check_failure_rate(payments(count, rate), NOW) is None


@pytest.mark.parametrize(
    ("rate", "severity"),
    [(0.20, Severity.WARNING), (0.37, Severity.CRITICAL)],
)
def test_failure_rate_alert(rate, severity):
    alert = check_failure_rate(payments(rate=rate), NOW)

    assert alert is not None
    assert alert.rule == "payment_failure_rate_high"
    assert alert.severity == severity
    assert alert.observed == rate
    assert alert.minute == MINUTE
    assert alert.detected_at == NOW


def test_schema_drift():
    assert check_schema_drift(payments(drift=0), NOW) is None

    alert = check_schema_drift(payments(drift=3), NOW)
    assert alert is not None
    assert alert.rule == "payment_schema_drift"
    assert alert.observed == 3


@pytest.mark.parametrize(
    ("lag", "severity"),
    [
        (None, None),
        (1.5, None),
        (120.0, None),
        (300.0, Severity.WARNING),
        (5742.0, Severity.CRITICAL),
    ],
)
def test_ingestion_lag(lag, severity):
    alert = check_ingestion_lag(LagMinute(MINUTE, 10, lag), NOW)

    if severity is None:
        assert alert is None
    else:
        assert alert is not None
        assert alert.severity == severity


HISTORY = [10, 9, 11, 10, 10, 12, 8, 10, 11, 9]


@pytest.mark.parametrize(
    ("count", "history", "severity"),
    [
        (10, HISTORY, None),
        (3, HISTORY, None),
        (2, HISTORY, Severity.WARNING),
        (0, HISTORY, Severity.CRITICAL),
        (0, [], None),
        (0, [1, 2, 1, 0, 2], None),
    ],
    ids=["normal", "at_limit", "drop", "zero", "no_history", "low_baseline"],
)
def test_order_volume(count, history, severity):
    alert = check_order_volume(OrdersMinute(MINUTE, count), history, NOW)

    if severity is None:
        assert alert is None
    else:
        assert alert is not None
        assert alert.severity == severity
        assert alert.rule == "order_volume_drop"
