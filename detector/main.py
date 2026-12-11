import argparse
import os
import time
from datetime import UTC, datetime

from confluent_kafka import Producer

from consumer.db import connect
from detector.alert import Alert
from detector.engine import HISTORY_WINDOW, AlertTracker, detect
from detector.rules import LagMinute, OrdersMinute, PaymentsMinute

TOPIC = "alerts"

ORDERS_SQL = """
    select minute, order_count from (
        select minute, order_count
        from analytics.metrics_orders_per_minute
        where minute < date_trunc('minute', now())
        order by minute desc
        limit %s
    ) recent
    order by minute
"""

PAYMENTS_SQL = """
    select minute, payment_count, failure_rate, schema_drift_count from (
        select minute, payment_count, failure_rate, schema_drift_count
        from analytics.metrics_payments_per_minute
        where minute < date_trunc('minute', now())
        order by minute desc
        limit %s
    ) recent
    order by minute
"""

LAG_SQL = """
    select minute, event_count, max_lag_seconds from (
        select minute, event_count, max_lag_seconds
        from analytics.metrics_ingestion_lag_per_minute
        where minute < date_trunc('minute', now())
        order by minute desc
        limit %s
    ) recent
    order by minute
"""


def _float(value) -> float | None:
    return None if value is None else float(value)


def read_metrics(conn):
    orders = [OrdersMinute(m, c) for m, c in conn.execute(ORDERS_SQL, (HISTORY_WINDOW + 1,))]
    payments = [
        PaymentsMinute(m, count, _float(rate), drift)
        for m, count, rate, drift in conn.execute(PAYMENTS_SQL, (1,))
    ]
    lags = [LagMinute(m, count, _float(lag)) for m, count, lag in conn.execute(LAG_SQL, (1,))]
    return orders, payments, lags


def report(err, msg) -> None:
    if err is not None:
        print(f"Échec d'envoi : {err}")


def run_cycle(conn, producer: Producer, tracker: AlertTracker) -> list[Alert]:
    orders, payments, lags = read_metrics(conn)
    alerts = detect(orders, payments, lags, datetime.now(UTC))
    fresh = tracker.new_alerts(alerts)
    for alert in fresh:
        producer.produce(TOPIC, key=alert.rule, value=alert.to_json(), callback=report)
    producer.flush(10)
    return fresh


def main() -> None:
    parser = argparse.ArgumentParser(description="Détecteur d'anomalies sur les métriques")
    parser.add_argument("--interval", type=float, default=15.0, help="secondes entre deux cycles")
    parser.add_argument("--once", action="store_true", help="un seul cycle, puis quitte")
    args = parser.parse_args()

    conn = connect()
    conn.autocommit = True
    servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    producer = Producer({"bootstrap.servers": servers})
    tracker = AlertTracker()

    try:
        while True:
            for alert in run_cycle(conn, producer, tracker):
                print(f"[{alert.severity}] {alert.rule} : {alert.message}")
            if args.once:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        conn.close()


if __name__ == "__main__":
    main()
