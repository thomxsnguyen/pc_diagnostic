from __future__ import annotations

import logging
import time
from math import ceil
from threading import Lock
from typing import TYPE_CHECKING, Any

from pc_diagnostic.alerts.evaluator import AlertEvaluator
from pc_diagnostic.alerts.models import DEFAULT_ALERT_RULES, AlertRule

if TYPE_CHECKING:
    from pc_diagnostic.alerts.dispatcher import AlertDispatcher
    from pc_diagnostic.alerts.models import Incident
    from pc_diagnostic.cache import RollingCache
    from pc_diagnostic.models import CacheHealth, Snapshot

logger = logging.getLogger(__name__)

try:
    from PySide6.QtCore import QObject, Qt, QTimer, Signal

    PYSIDE6_AVAILABLE = True
except ImportError:
    PYSIDE6_AVAILABLE = False

    # Fallback dummy class and decorator for non-GUI environments
    class QObject:  # type: ignore[no-redef]
        def __init__(self, parent: Any = None) -> None:
            self._parent = parent

    class Signal:  # type: ignore[no-redef]
        def __init__(self, *args: Any) -> None:
            self._callbacks: list[Any] = []

        def connect(self, slot: Any) -> None:
            self._callbacks.append(slot)

        def emit(self, *args: Any) -> None:
            for cb in self._callbacks:
                try:
                    cb(*args)
                except Exception as e:
                    logger.exception(f"Error in signal callback: {e}")


class TelemetryBridge(QObject):
    """Thread-safe event and telemetry bridge connecting the backend telemetry pipeline

    to Qt's reactive UI event loop.
    """

    _snapshot_ready = Signal()
    snapshot_updated = Signal(object)
    alert_triggered = Signal(object)
    active_alerts_count_changed = Signal(int)
    cache_health_changed = Signal(object)
    collector_status_changed = Signal(bool)
    diagnosis_completed = Signal(str)

    def __init__(
        self,
        cache: RollingCache,
        dispatcher: AlertDispatcher | None = None,
        evaluator: AlertEvaluator | None = None,
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self._cache = cache
        self._dispatcher = dispatcher
        self._evaluator = evaluator or AlertEvaluator(list(DEFAULT_ALERT_RULES))
        self._timer: Any = None
        self._is_active: bool = False
        self._last_snapshot: Snapshot | None = None

        self._notification_lock = Lock()
        self._queued = False
        self._last_delivery = 0.0
        self._interval_ms = 1000
        self._delivery_timer: Any = None
        if PYSIDE6_AVAILABLE:
            self._snapshot_ready.connect(
                self._consume_notification, Qt.ConnectionType.QueuedConnection
            )
            self._delivery_timer = QTimer(self)
            self._delivery_timer.setSingleShot(True)
            self._delivery_timer.setTimerType(Qt.TimerType.PreciseTimer)
            self._delivery_timer.timeout.connect(self._publish_latest)
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._on_tick)

    @property
    def cache(self) -> RollingCache:
        return self._cache

    @property
    def dispatcher(self) -> AlertDispatcher | None:
        return self._dispatcher

    @property
    def evaluator(self) -> AlertEvaluator:
        return self._evaluator

    def start(self, interval_ms: int = 1000) -> None:
        """Start the periodic UI state synchronization timer."""
        self._interval_ms = interval_ms
        self._last_delivery = 0.0
        self._is_active = True
        if self._timer is not None:
            self._cache.subscribe(self._queue_notification)
            self._timer.start(interval_ms)
            # Trigger immediate first tick
            self._on_tick()
        logger.debug(f"TelemetryBridge started with interval {interval_ms}ms")

    def stop(self) -> None:
        """Stop the UI update timer."""
        self._is_active = False
        if self._timer is not None:
            self._cache.unsubscribe(self._queue_notification)
            self._timer.stop()
            self._delivery_timer.stop()
        logger.debug("TelemetryBridge stopped")

    def update_rule_threshold(
        self,
        rule_id: str,
        threshold: float,
        duration_s: float | None = None,
        hysteresis_offset: float | None = None,
    ) -> None:
        """Dynamically update an alert rule configuration in the evaluator."""
        updated_rules: list[AlertRule] = []
        for rule in self._evaluator.rules:
            if rule.id == rule_id:
                new_rule = AlertRule(
                    id=rule.id,
                    metric=rule.metric,
                    condition=rule.condition,
                    threshold=threshold,
                    duration_s=duration_s
                    if duration_s is not None
                    else rule.duration_s,
                    hysteresis_offset=(
                        hysteresis_offset
                        if hysteresis_offset is not None
                        else rule.hysteresis_offset
                    ),
                    cooldown_s=rule.cooldown_s,
                )
                updated_rules.append(new_rule)
                if rule_id in self._evaluator.incidents:
                    self._evaluator.incidents[rule_id].rule = new_rule
            else:
                updated_rules.append(rule)
        self._evaluator.rules = updated_rules

        # Trigger immediate re-evaluation against latest snapshot
        latest = self._cache.latest()
        if latest is not None:
            now = time.time()
            health = self._cache.health()
            transitions = self._evaluator.evaluate(latest, health.age_s, now)
            for incident, _old_state, _new_state in transitions:
                self.alert_triggered.emit(incident)

            firing_count = sum(
                1
                for inc in self._evaluator.incidents.values()
                if hasattr(inc.state, "name") and inc.state.name == "FIRING"
            )
            self.active_alerts_count_changed.emit(firing_count)

    def _queue_notification(self) -> None:
        # Called by the producer; only the GUI thread touches widgets and timers.
        with self._notification_lock:
            if self._queued:
                return
            self._queued = True
        self._snapshot_ready.emit()

    def _consume_notification(self) -> None:
        with self._notification_lock:
            self._queued = False
        if self._is_active:
            self._publish_latest()

    def _publish_latest(self) -> None:
        snapshot = self._cache.latest()
        if snapshot is None or snapshot is self._last_snapshot:
            return
        now = time.monotonic()
        remaining_ms = self._interval_ms - (now - self._last_delivery) * 1000
        if self._is_active and remaining_ms > 0 and self._delivery_timer is not None:
            if not self._delivery_timer.isActive():
                self._delivery_timer.start(ceil(remaining_ms))
            return
        self._last_delivery = now
        self._last_snapshot = snapshot
        self.snapshot_updated.emit(snapshot)

    def _on_tick(self) -> None:
        """Internal timer callback executing on the Qt main UI thread."""
        try:
            now = time.time()
            # 1. Fetch latest snapshot
            latest_snap = self._cache.latest()
            self._publish_latest()

            # 2. Fetch cache health
            health = self._cache.health()
            self.cache_health_changed.emit(health)

            # 3. Determine and emit collector active/stale status
            is_healthy = health.age_s <= 2.0
            self.collector_status_changed.emit(is_healthy)

            # 4. Evaluate alert transitions
            if latest_snap is not None:
                transitions = self._evaluator.evaluate(latest_snap, health.age_s, now)
                for incident, _old_state, _new_state in transitions:
                    self.alert_triggered.emit(incident)

                firing_count = sum(
                    1
                    for inc in self._evaluator.incidents.values()
                    if hasattr(inc.state, "name") and inc.state.name == "FIRING"
                )
                self.active_alerts_count_changed.emit(firing_count)

        except Exception as e:
            logger.exception(f"Error during TelemetryBridge tick: {e}")

    def get_latest_snapshot(self) -> Snapshot | None:
        """Thread-safe getter for the most recent snapshot."""
        return self._cache.latest()

    def get_series(self, metric: str, n: int = 60) -> list[float]:
        """Thread-safe getter for a historical metric time-series."""
        return self._cache.series(metric, n)

    def get_health(self) -> CacheHealth:
        """Thread-safe getter for cache capacity and age health metrics."""
        return self._cache.health()

    def emit_alert(self, incident: Incident) -> None:
        """Emit an alert triggered event across Qt widgets."""
        self.alert_triggered.emit(incident)

    def emit_diagnosis(self, report_markdown: str) -> None:
        """Emit a completed AI diagnostic markdown report."""
        self.diagnosis_completed.emit(report_markdown)
