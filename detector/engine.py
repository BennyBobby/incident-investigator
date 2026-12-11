from collections.abc import Sequence
from datetime import datetime

from detector.alert import Alert
from detector.rules import (
    DEFAULT,
    LagMinute,
    OrdersMinute,
    PaymentsMinute,
    Thresholds,
    check_failure_rate,
    check_ingestion_lag,
    check_order_volume,
    check_schema_drift,
)

HISTORY_WINDOW = 10


def detect(
    orders: Sequence[OrdersMinute],
    payments: Sequence[PaymentsMinute],
    lags: Sequence[LagMinute],
    now: datetime,
    t: Thresholds = DEFAULT,
) -> list[Alert]:
    """Évalue la dernière minute de chaque métrique (listes triées par minute croissante)."""
    candidates: list[Alert | None] = []
    if payments:
        candidates.append(check_failure_rate(payments[-1], now, t))
        candidates.append(check_schema_drift(payments[-1], now))
    if lags:
        candidates.append(check_ingestion_lag(lags[-1], now, t))
    if orders:
        history = [row.order_count for row in orders[-HISTORY_WINDOW - 1 : -1]]
        candidates.append(check_order_volume(orders[-1], history, now, t))
    return [alert for alert in candidates if alert is not None]


class AlertTracker:
    """Retient les règles déjà ouvertes pour ne publier une alerte qu'une fois par incident."""

    def __init__(self) -> None:
        self._open: set[str] = set()

    def new_alerts(self, alerts: list[Alert]) -> list[Alert]:
        fresh = [alert for alert in alerts if alert.rule not in self._open]
        self._open = {alert.rule for alert in alerts}
        return fresh
