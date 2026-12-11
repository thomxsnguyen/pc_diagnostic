"""Build a fresh application window on a deterministic synthetic telemetry stream."""

import time

from PySide6.QtCore import QTimer

from pc_diagnostic.cache import RollingCache
from pc_diagnostic.gui.app import MainWindow
from pc_diagnostic.gui.bridge import TelemetryBridge
from pc_diagnostic.models import MetricReading, MetricUnit, Snapshot


class EmptyVault:
    def has_token(self, provider):
        return False

    def get_token(self, provider):
        return None


def make_window():
    cache = RollingCache()
    bridge = TelemetryBridge(cache)
    window = MainWindow(bridge, credential_service=EmptyVault())
    readings = [
        MetricReading("cpu.utilization.total", 91, MetricUnit.PERCENT, "QA"),
        MetricReading("memory.utilization", 62, MetricUnit.PERCENT, "QA"),
        MetricReading("system.temperature.cpu", 76, MetricUnit.CELSIUS, "QA"),
    ]
    for pid, name, cpu in [(7, "QA Renderer", 82), (8, "QA Editor", 9)]:
        readings.append(
            MetricReading(
                "process.cpu_percent",
                cpu,
                MetricUnit.PERCENT,
                "QA",
                {"pid": str(pid), "name": name, "type": "cpu_top"},
            )
        )

    def publish():
        cache.push(Snapshot(timestamp=time.time(), readings=readings))

    publish()
    timer = QTimer(window)
    timer.timeout.connect(publish)
    timer.start(500)
    bridge.start(500)
    return window, bridge, timer
