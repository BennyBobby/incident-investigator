from dataclasses import dataclass
from datetime import datetime
from statistics import median

from detector.alert import Alert, Severity


@dataclass(frozen=True)
class Thresholds:
    failure_rate_warning: float = 0.15
    failure_rate_critical: float = 0.30
    min_payments: int = 10
    lag_warning_s: float = 120.0
    lag_critical_s: float = 600.0
    volume_drop_ratio: float = 0.3
    volume_min_baseline: float = 5.0


DEFAULT = Thresholds()


@dataclass(frozen=True)
class PaymentsMinute:
    minute: datetime
    payment_count: int
    failure_rate: float | None
    schema_drift_count: int


@dataclass(frozen=True)
class OrdersMinute:
    minute: datetime
    order_count: int


@dataclass(frozen=True)
class LagMinute:
    minute: datetime
    event_count: int
    max_lag_seconds: float | None


def check_failure_rate(row: PaymentsMinute, now: datetime, t: Thresholds = DEFAULT) -> Alert | None:
    if row.failure_rate is None or row.payment_count < t.min_payments:
        return None
    if row.failure_rate <= t.failure_rate_warning:
        return None
    critical = row.failure_rate > t.failure_rate_critical
    threshold = t.failure_rate_critical if critical else t.failure_rate_warning
    return Alert(
        rule="payment_failure_rate_high",
        metric="metrics_payments_per_minute.failure_rate",
        minute=row.minute,
        observed=row.failure_rate,
        threshold=threshold,
        severity=Severity.CRITICAL if critical else Severity.WARNING,
        message=f"Taux d'échec des paiements à {row.failure_rate:.0%} (seuil {threshold:.0%})",
        detected_at=now,
    )


def check_schema_drift(row: PaymentsMinute, now: datetime) -> Alert | None:
    if row.schema_drift_count == 0:
        return None
    return Alert(
        rule="payment_schema_drift",
        metric="metrics_payments_per_minute.schema_drift_count",
        minute=row.minute,
        observed=row.schema_drift_count,
        threshold=0,
        severity=Severity.WARNING,
        message=f"{row.schema_drift_count} paiement(s) reçus au format dérivé (amount_cents)",
        detected_at=now,
    )


def check_ingestion_lag(row: LagMinute, now: datetime, t: Thresholds = DEFAULT) -> Alert | None:
    if row.max_lag_seconds is None or row.max_lag_seconds <= t.lag_warning_s:
        return None
    critical = row.max_lag_seconds > t.lag_critical_s
    threshold = t.lag_critical_s if critical else t.lag_warning_s
    return Alert(
        rule="ingestion_lag_high",
        metric="metrics_ingestion_lag_per_minute.max_lag_seconds",
        minute=row.minute,
        observed=row.max_lag_seconds,
        threshold=threshold,
        severity=Severity.CRITICAL if critical else Severity.WARNING,
        message=(
            f"Retard d'ingestion maximal de {row.max_lag_seconds:.0f} s (seuil {threshold:.0f} s)"
        ),
        detected_at=now,
    )


def check_order_volume(
    row: OrdersMinute, history: list[int], now: datetime, t: Thresholds = DEFAULT
) -> Alert | None:
    if not history:
        return None
    baseline = median(history)
    if baseline < t.volume_min_baseline:
        return None
    limit = baseline * t.volume_drop_ratio
    if row.order_count >= limit:
        return None
    return Alert(
        rule="order_volume_drop",
        metric="metrics_orders_per_minute.order_count",
        minute=row.minute,
        observed=row.order_count,
        threshold=limit,
        severity=Severity.CRITICAL if row.order_count == 0 else Severity.WARNING,
        message=f"{row.order_count} commande(s) alors que la normale est d'environ {baseline:.0f}",
        detected_at=now,
    )
