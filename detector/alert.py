import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import StrEnum


class Severity(StrEnum):
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass(frozen=True)
class Alert:
    rule: str
    metric: str
    minute: datetime
    observed: float
    threshold: float
    severity: Severity
    message: str
    detected_at: datetime
    alert_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    schema_version: int = 1

    def to_json(self) -> str:
        data = asdict(self)
        data["minute"] = self.minute.isoformat()
        data["detected_at"] = self.detected_at.isoformat()
        return json.dumps(data)
