from dataclasses import dataclass
from enum import StrEnum


class FaultKind(StrEnum):
    PAYMENT_FAILURES = "payment_failures"
    SCHEMA_DRIFT = "schema_drift"
    LATE_EVENTS = "late_events"


@dataclass(frozen=True)
class Fault:
    kind: FaultKind
    start_s: float
    duration_s: float

    def active(self, elapsed_s: float) -> bool:
        return self.start_s <= elapsed_s < self.start_s + self.duration_s

    @classmethod
    def parse(cls, spec: str) -> "Fault":
        kind, start, duration = spec.split(":")
        return cls(FaultKind(kind), float(start), float(duration))
