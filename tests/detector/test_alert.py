import json
from datetime import UTC, datetime

from detector.alert import Alert, Severity


def make_alert() -> Alert:
    return Alert(
        rule="payment_failure_rate_high",
        metric="metrics_payments_per_minute.failure_rate",
        minute=datetime(2026, 12, 6, 20, 25, tzinfo=UTC),
        observed=0.37,
        threshold=0.15,
        severity=Severity.CRITICAL,
        message="Taux d'échec des paiements à 37 % (seuil 15 %)",
        detected_at=datetime(2026, 12, 6, 20, 27, tzinfo=UTC),
    )


def test_to_json_is_valid_and_complete():
    data = json.loads(make_alert().to_json())

    assert data["rule"] == "payment_failure_rate_high"
    assert data["severity"] == "critical"
    assert data["minute"] == "2026-12-06T20:25:00+00:00"
    assert data["observed"] == 0.37
    assert data["schema_version"] == 1


def test_each_alert_gets_its_own_id():
    assert make_alert().alert_id != make_alert().alert_id
