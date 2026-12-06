import random
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from producer.faults import Fault, FaultKind

LATE_BY = timedelta(minutes=5)


@dataclass(frozen=True)
class Event:
    topic: str
    key: str
    value: dict


class EventGenerator:
    def __init__(
        self,
        seed: int | None = None,
        faults: list[Fault] | None = None,
        base_failure_rate: float = 0.03,
    ):
        self._rng = random.Random(seed)
        self._faults = faults or []
        self._base_failure_rate = base_failure_rate

    def _active(self, kind: FaultKind, elapsed_s: float) -> bool:
        return any(f.kind == kind and f.active(elapsed_s) for f in self._faults)

    def _uuid(self) -> str:
        return str(uuid.UUID(int=self._rng.getrandbits(128), version=4))

    def tick(self, elapsed_s: float, now: datetime | None = None) -> list[Event]:
        now = now or datetime.now(UTC)
        late = self._active(FaultKind.LATE_EVENTS, elapsed_s)
        ts = (now - LATE_BY if late else now).isoformat()

        user_id = f"user-{self._rng.randint(1, 500)}"
        order_id = self._uuid()
        amount = round(self._rng.uniform(5, 300), 2)

        if self._active(FaultKind.PAYMENT_FAILURES, elapsed_s):
            failure_rate = 0.6
        else:
            failure_rate = self._base_failure_rate
        status = "failed" if self._rng.random() < failure_rate else "succeeded"

        payment = {
            "payment_id": self._uuid(),
            "order_id": order_id,
            "status": status,
            "amount": amount,
            "event_time": ts,
        }
        if self._active(FaultKind.SCHEMA_DRIFT, elapsed_s):
            payment["amount_cents"] = round(payment.pop("amount") * 100)

        events = [
            Event(
                "orders",
                order_id,
                {
                    "order_id": order_id,
                    "user_id": user_id,
                    "amount": amount,
                    "event_time": ts,
                },
            ),
            Event("payments", order_id, payment),
        ]
        for _ in range(self._rng.randint(1, 3)):
            events.append(
                Event(
                    "clicks",
                    user_id,
                    {
                        "click_id": self._uuid(),
                        "user_id": user_id,
                        "page": self._rng.choice(["home", "product", "cart", "checkout"]),
                        "event_time": ts,
                    },
                )
            )
        return events
