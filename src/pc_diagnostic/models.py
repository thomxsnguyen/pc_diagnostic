from dataclasses import dataclass, field
from enum import Enum


class MetricUnit(Enum):
    PERCENT = "PERCENT"
    BYTES = "BYTES"
    BYTES_PER_SEC = "BYTES_PER_SEC"
    HERTZ = "HERTZ"
    CELSIUS = "CELSIUS"
    RPM = "RPM"
    COUNT = "COUNT"
    SECONDS = "SECONDS"
    INFO = "INFO"  # For metadata / static specs
    VOLTS = "VOLTS"


@dataclass(frozen=True)
class MetricReading:
    metric: str
    value: float
    unit: MetricUnit
    source: str
    tags: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Snapshot:
    timestamp: float
    readings: list[MetricReading]


@dataclass(frozen=True)
class CacheHealth:
    size: int
    max_size: int
    last_updated: float
    age_s: float


def valid_temperature(value: object) -> bool:
    """Plausible operating range for the monitor's consumer hardware sensors."""
    return isinstance(value, (int, float)) and 0 <= value <= 150


def high_temperature(*readings: float) -> bool | None:
    """Return whether any observed CPU/GPU temperature reaches the alert threshold."""
    available = [value for value in readings if valid_temperature(value)]
    return max(available) >= 80.0 if available else None
