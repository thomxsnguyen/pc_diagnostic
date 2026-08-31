from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pc_diagnostic.alerts.models import Incident
    from pc_diagnostic.gui.app import MainWindow
    from pc_diagnostic.gui.bridge import TelemetryBridge
    from pc_diagnostic.models import Snapshot

logger = logging.getLogger(__name__)

try:
    from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, Qt
    from PySide6.QtGui import (
        QAction,
        QColor,
        QFont,
        QFontMetrics,
        QIcon,
        QMouseEvent,
        QPainter,
        QPaintEvent,
        QPixmap,
    )
    from PySide6.QtWidgets import (
        QApplication,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QMenu,
        QSystemTrayIcon,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )

    PYSIDE6_AVAILABLE = True
except ImportError:
    PYSIDE6_AVAILABLE = False
    QObject = object  # type: ignore[misc,assignment]
    QWidget = object  # type: ignore[misc,assignment]


if PYSIDE6_AVAILABLE:

    class MiniHud(QWidget):
        """Small always-on-top telemetry overlay that can be dragged anywhere."""

        def __init__(self, bridge: TelemetryBridge, parent: Any = None) -> None:
            super().__init__(parent)
            self.bridge = bridge
            self._drag_offset: QPoint | None = None
            self.setWindowTitle("PC Diagnostic Mini HUD")
            self.setWindowFlags(
                Qt.WindowType.Tool
                | Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.WindowStaysOnTopHint
            )
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setFixedSize(250, 142)
            self._init_ui()
            self.bridge.snapshot_updated.connect(self.update_snapshot)

        def _init_ui(self) -> None:
            self.setObjectName("mini_hud")
            self.setStyleSheet(
                "QLabel { color: #ECEEF1; font-size: 11px; }"
            )
            layout = QVBoxLayout(self)
            layout.setContentsMargins(14, 10, 14, 10)
            layout.setSpacing(6)

            title_row = QHBoxLayout()
            title_row.setContentsMargins(0, 0, 0, 0)
            title_row.setSpacing(6)
            title = QLabel("PC DIAGNOSTIC")
            title.setStyleSheet("font-size: 11px; font-weight: 700; color: #93C5FD;")
            title_row.addWidget(title)
            title_row.addStretch(1)

            self.minimize_button = QToolButton(self)
            self.minimize_button.setObjectName("hud_minimize_button")
            self.minimize_button.setText("\N{MINUS SIGN}")
            self.minimize_button.setToolTip("Minimize mini HUD")
            self.minimize_button.setAccessibleName("Minimize mini HUD")
            self.minimize_button.setFixedSize(20, 20)
            self.minimize_button.setStyleSheet(
                "QToolButton { background: transparent; color: #A6ABB3; "
                "border: none; border-radius: 3px; font-size: 16px; "
                "font-weight: 600; padding: 0; } "
                "QToolButton:hover { background: rgba(255, 255, 255, 18); "
                "color: #ECEEF1; }"
            )
            self.minimize_button.clicked.connect(self._minimize_overlay)
            title_row.addWidget(self.minimize_button)
            layout.addLayout(title_row)

            grid = QGridLayout()
            grid.setHorizontalSpacing(18)
            grid.setVerticalSpacing(5)
            self.cpu_label = QLabel("CPU  —")
            self.ram_label = QLabel("RAM  —")
            self.gpu_label = QLabel("GPU  —")
            self.temp_label = QLabel("TEMP —")
            grid.addWidget(self.cpu_label, 0, 0)
            grid.addWidget(self.ram_label, 0, 1)
            grid.addWidget(self.gpu_label, 1, 0)
            grid.addWidget(self.temp_label, 1, 1)
            layout.addLayout(grid)

            self.process_label = QLabel("Top process: —")
            self.process_label.setStyleSheet("color: #A6ABB3; font-size: 10px;")
            self.process_label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(self.process_label)

        def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
            """Paint a reliable translucent card behind the frameless HUD."""
            super().paintEvent(event)
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QColor(48, 52, 59, 235))
            painter.setBrush(QColor(21, 23, 27, 218))
            painter.drawRoundedRect(
                QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6.0, 6.0
            )
            painter.end()

        def _minimize_overlay(self) -> None:
            self.showMinimized()

        @staticmethod
        def _metric(snapshot: Snapshot, names: tuple[str, ...]) -> float | None:
            for reading in snapshot.readings:
                if reading.metric in names:
                    return float(reading.value)
            return None

        def update_snapshot(self, snapshot: Snapshot) -> None:
            cpu = self._metric(snapshot, ("cpu.utilization.total",))
            ram = self._metric(snapshot, ("memory.utilization",))
            gpu = self._metric(
                snapshot, ("gpu.utilization.total", "gpu.utilization")
            )
            temp = self._metric(
                snapshot,
                (
                    "system.temperature.cpu",
                    "thermal.cpu_temp",
                    "thermal.cpu.temp",
                    "thermal.cpu.package_temp",
                ),
            )
            self.cpu_label.setText(
                f"CPU  {cpu:.0f}%" if cpu is not None else "CPU  N/A"
            )
            self.ram_label.setText(
                f"RAM  {ram:.0f}%" if ram is not None else "RAM  N/A"
            )
            self.gpu_label.setText(
                f"GPU  {gpu:.0f}%" if gpu is not None else "GPU  N/A"
            )
            self.temp_label.setText(
                f"TEMP {temp:.0f}°C" if temp is not None else "TEMP N/A"
            )

            processes = [
                reading
                for reading in snapshot.readings
                if reading.metric == "process.cpu_percent"
                and reading.tags.get("type") == "cpu_top"
            ]
            if processes:
                top = max(processes, key=lambda reading: reading.value)
                name = top.tags.get("name", "Unknown")
                self.process_label.setText(
                    f"Top process: {name} ({float(top.value):.1f}% CPU)"
                )
            else:
                self.process_label.setText("Top process: N/A")

        def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
            if event.button() == Qt.MouseButton.LeftButton:
                self._drag_offset = (
                    event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                )
                event.accept()
                return
            super().mousePressEvent(event)

        def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
            if (
                self._drag_offset is not None
                and event.buttons() & Qt.MouseButton.LeftButton
            ):
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                event.accept()
                return
            super().mouseMoveEvent(event)

        def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
            self._drag_offset = None
            super().mouseReleaseEvent(event)


    class TrayManager(QObject):
        """Own the system tray icon, its actions, notifications, and mini HUD."""

        def __init__(
            self,
            main_window: MainWindow,
            bridge: TelemetryBridge,
            parent: Any = None,
        ) -> None:
            super().__init__(parent or main_window)
            self.main_window = main_window
            self.bridge = bridge
            self._quitting = False
            self._last_cpu: float | None = None
            self._last_ram: float | None = None
            self._last_gpu: float | None = None
            self._last_temp: float | None = None
            self.mini_hud = MiniHud(bridge)

            labels = ("CPU", "RAM", "GPU", "TEMP")
            created_icons = {
                label: QSystemTrayIcon(
                    self._render_metric_icon(label, "N/A"),
                    self,
                )
                for label in reversed(labels)
            }
            self.metric_tray_icons = {
                label: created_icons[label] for label in labels
            }
            self.tray_icon = self.metric_tray_icons["CPU"]
            self.menu = QMenu(main_window)
            self.open_action = QAction("Open Dashboard", self)
            self.hud_action = QAction("Toggle Mini HUD", self)
            self.diagnose_action = QAction("Run AI Diagnosis", self)
            self.quit_action = QAction("Quit", self)
            self.menu.addAction(self.open_action)
            self.menu.addAction(self.hud_action)
            self.menu.addAction(self.diagnose_action)
            self.menu.addSeparator()
            self.menu.addAction(self.quit_action)
            for label, icon in self.metric_tray_icons.items():
                icon.setContextMenu(self.menu)
                icon.setToolTip(f"PC Diagnostic — {label} waiting for telemetry")
                icon.activated.connect(self._on_activated)

            self.open_action.triggered.connect(self.open_dashboard)
            self.hud_action.triggered.connect(self.toggle_mini_hud)
            self.diagnose_action.triggered.connect(self.run_diagnosis)
            self.quit_action.triggered.connect(self.quit_application)
            self.bridge.snapshot_updated.connect(self._on_snapshot)
            self.bridge.alert_triggered.connect(self._on_alert)

        @staticmethod
        def is_available() -> bool:
            return QSystemTrayIcon.isSystemTrayAvailable()

        def start(self) -> bool:
            if not self.is_available():
                logger.info("No system tray is available; tray mode is disabled")
                return False
            self.main_window.installEventFilter(self)
            for icon in self.metric_tray_icons.values():
                icon.show()
            return True

        def eventFilter(  # noqa: N802
            self, watched: QObject, event: QEvent
        ) -> bool:
            if (
                watched is self.main_window
                and event.type() == QEvent.Type.Close
                and not self._quitting
                and self.tray_icon.isVisible()
            ):
                self.main_window.hide()
                self.tray_icon.showMessage(
                    "PC Diagnostic",
                    "Monitoring continues in the system tray.",
                    QSystemTrayIcon.MessageIcon.Information,
                    2500,
                )
                return True
            return super().eventFilter(watched, event)

        def open_dashboard(self) -> None:
            self.main_window.showNormal()
            self.main_window.raise_()
            self.main_window.activateWindow()

        def toggle_mini_hud(self) -> None:
            if self.mini_hud.isVisible():
                self.mini_hud.hide()
            else:
                snapshot = self.bridge.get_latest_snapshot()
                if snapshot is not None:
                    self.mini_hud.update_snapshot(snapshot)
                self.mini_hud.show()

        def run_diagnosis(self) -> None:
            self.open_dashboard()
            self.main_window._switch_view(4)
            self.main_window.nav_buttons[4].setChecked(True)
            self.main_window.diagnostics_view.start_diagnosis()

        def quit_application(self) -> None:
            self._quitting = True
            self.mini_hud.close()
            for icon in self.metric_tray_icons.values():
                icon.hide()
            self.main_window.close()
            app = QApplication.instance()
            if app is not None:
                app.quit()

        def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
            if reason in (
                QSystemTrayIcon.ActivationReason.Trigger,
                QSystemTrayIcon.ActivationReason.DoubleClick,
            ):
                self.open_dashboard()

        def _on_snapshot(self, snapshot: Snapshot) -> None:
            self._last_cpu = MiniHud._metric(snapshot, ("cpu.utilization.total",))
            self._last_ram = MiniHud._metric(snapshot, ("memory.utilization",))
            self._last_gpu = MiniHud._metric(
                snapshot, ("gpu.utilization.total", "gpu.utilization")
            )
            self._last_temp = MiniHud._metric(
                snapshot,
                (
                    "system.temperature.cpu",
                    "thermal.cpu_temp",
                    "thermal.cpu.temp",
                    "thermal.cpu.package_temp",
                ),
            )
            values = {
                "CPU": (
                    f"{self._last_cpu:.0f}%"
                    if self._last_cpu is not None
                    else "N/A"
                ),
                "RAM": (
                    f"{self._last_ram:.0f}%"
                    if self._last_ram is not None
                    else "N/A"
                ),
                "GPU": (
                    f"{self._last_gpu:.0f}%"
                    if self._last_gpu is not None
                    else "N/A"
                ),
                "TEMP": (
                    f"{self._last_temp:.0f}°"
                    if self._last_temp is not None
                    else "N/A"
                ),
            }
            for label, value in values.items():
                icon = self.metric_tray_icons[label]
                icon.setIcon(self._render_metric_icon(label, value))
                icon.setToolTip(f"PC Diagnostic — {label} {value}")

        def _on_alert(self, incident: Incident) -> None:
            state = getattr(incident.state, "value", str(incident.state))
            if state != "FIRING" or not self.tray_icon.isVisible():
                return
            rule = incident.rule
            self.tray_icon.showMessage(
                "PC Diagnostic Alert",
                f"{rule.id}: {incident.value:.1f} (limit {rule.threshold:.1f})",
                QSystemTrayIcon.MessageIcon.Critical,
                5000,
            )

        @staticmethod
        def _render_metric_icon(label: str, value: str) -> QIcon:
            pixmap = QPixmap(48, 44)
            pixmap.fill(Qt.GlobalColor.transparent)
            pixmap.setDevicePixelRatio(2.0)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QColor("#ECEEF1"))

            label_font = QFont()
            label_font.setBold(True)
            label_size = 8
            label_font.setPixelSize(label_size)
            while (
                QFontMetrics(label_font).horizontalAdvance(label) > 21
                and label_size > 7
            ):
                label_size -= 1
                label_font.setPixelSize(label_size)
            painter.setFont(label_font)
            painter.drawText(
                QRectF(0.0, 0.0, 24.0, 9.0),
                Qt.AlignmentFlag.AlignCenter,
                label,
            )

            value_font = QFont()
            value_font.setBold(True)
            font_size = 11
            value_font.setPixelSize(font_size)
            while (
                QFontMetrics(value_font).horizontalAdvance(value) > 21
                and font_size > 7
            ):
                font_size -= 1
                value_font.setPixelSize(font_size)
            painter.setFont(value_font)
            painter.drawText(
                QRectF(0.0, 8.0, 24.0, 14.0),
                Qt.AlignmentFlag.AlignCenter,
                value,
            )
            painter.end()
            return QIcon(pixmap)

else:

    class MiniHud:  # type: ignore[no-redef]
        def __init__(self, bridge: Any, parent: Any = None) -> None:
            raise RuntimeError("PySide6 is required for MiniHud")


    class TrayManager:  # type: ignore[no-redef]
        def __init__(self, main_window: Any, bridge: Any, parent: Any = None) -> None:
            raise RuntimeError("PySide6 is required for TrayManager")

        @staticmethod
        def is_available() -> bool:
            return False


__all__ = ["PYSIDE6_AVAILABLE", "MiniHud", "TrayManager"]
