from __future__ import annotations

import logging
import sys
from typing import TYPE_CHECKING, Any, cast

from pc_diagnostic.credentials import CredentialService
from pc_diagnostic.gui.bridge import PYSIDE6_AVAILABLE, TelemetryBridge
from pc_diagnostic.gui.single_instance import (
    SingleInstanceGuard,
    application_instance_key,
)
from pc_diagnostic.gui.theme import ThemeManager, ThemeMode
from pc_diagnostic.gui.tray import TrayManager
from pc_diagnostic.gui.views import (
    AlertsView,
    DiagnosticsView,
    OverviewView,
    ProcessesView,
    SensorsView,
    SettingsView,
)

if TYPE_CHECKING:
    from pc_diagnostic.alerts.dispatcher import AlertDispatcher
    from pc_diagnostic.cache import RollingCache
    from pc_diagnostic.models import CacheHealth

logger = logging.getLogger(__name__)

if PYSIDE6_AVAILABLE:
    from PySide6.QtWidgets import (
        QApplication,
        QButtonGroup,
        QHBoxLayout,
        QLabel,
        QMainWindow,
        QPushButton,
        QScrollArea,
        QStackedWidget,
        QVBoxLayout,
        QWidget,
    )

    from pc_diagnostic.gui.components.combo_box import ProfessionalComboBox
else:
    QMainWindow = object  # type: ignore[misc,assignment]


class MainWindow(QMainWindow):
    """Main desktop application window for PC Diagnostic."""

    def __init__(
        self,
        bridge: TelemetryBridge,
        theme_manager: ThemeManager | None = None,
        parent: Any = None,
        credential_service: CredentialService | None = None,
    ) -> None:
        if not PYSIDE6_AVAILABLE:
            raise RuntimeError(
                "PySide6 is not available. Please install PySide6 "
                "to run the desktop GUI."
            )
        super().__init__(parent)
        self.bridge = bridge
        self.theme_manager = theme_manager or ThemeManager()
        self.credential_service = credential_service or CredentialService()

        self.setWindowTitle("PC Diagnostic — Telemetry & AI Diagnostic Monitor")
        self.resize(1280, 900)

        self._init_ui()
        self._connect_signals()
        self.tray_manager = TrayManager(self, self.bridge)

        # Apply initial theme stylesheet
        self.setStyleSheet(self.theme_manager.get_stylesheet())
        self.overview_view.apply_theme(self.theme_manager.tokens)

    def _init_ui(self) -> None:
        """Construct the main window layout: Header + Sidebar + Content Stack."""
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Top Header Bar
        header = self._build_header()
        root_layout.addWidget(header)

        # 2. Main Body (Sidebar + View Stack)
        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        sidebar = self._build_sidebar()
        body_layout.addWidget(sidebar)

        # 3. Stacked View Container
        self.stack = QStackedWidget(self)
        self.overview_view = OverviewView(self.bridge)
        self.sensors_view = SensorsView(self.bridge)
        self.processes_view = ProcessesView(self.bridge)
        self.alerts_view = AlertsView(self.bridge)
        self.diagnostics_view = DiagnosticsView(
            self.bridge, credential_service=self.credential_service
        )
        self.settings_view = SettingsView(
            self.bridge, credential_service=self.credential_service
        )
        self.settings_view.set_provider_callback(self.diagnostics_view.set_provider)

        self.stack.addWidget(self.overview_view)  # Index 0
        self.stack.addWidget(self.sensors_view)  # Index 1
        self.stack.addWidget(self.processes_view)  # Index 2
        self.stack.addWidget(self.alerts_view)  # Index 3
        self.stack.addWidget(self.diagnostics_view)  # Index 4
        self.stack.addWidget(self.settings_view)  # Index 5

        content = QScrollArea(self)
        content.setWidgetResizable(True)
        content.setFrameShape(QScrollArea.Shape.NoFrame)
        content.setWidget(self.stack)
        body_layout.addWidget(content, stretch=1)
        root_layout.addLayout(body_layout, stretch=1)

    def _build_header(self) -> QWidget:
        """Create the top status and navigation header bar."""
        header_widget = QWidget(self)
        header_widget.setObjectName("top_header")
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(16, 8, 16, 8)
        header_layout.setSpacing(10)

        # Application title
        title_label = QLabel("PC DIAGNOSTIC")
        title_label.setObjectName("app_title")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        status_controls = QWidget(header_widget)
        status_controls.setObjectName("header_controls")
        status_layout = QHBoxLayout(status_controls)
        status_layout.setContentsMargins(4, 3, 4, 3)
        status_layout.setSpacing(4)

        # Cache Health Fill Indicator
        self.cache_badge = QLabel("Cache: 0/300")
        self.cache_badge.setObjectName("cache_badge")
        status_layout.addWidget(self.cache_badge)

        # Active Alerts Badge
        self.alert_badge = QLabel("0 Alerts")
        self.alert_badge.setProperty("class", "alert_badge")
        self.alert_badge.setProperty("active", False)
        status_layout.addWidget(self.alert_badge)

        # Theme Switcher Selector
        self.theme_combo = ProfessionalComboBox()
        self.theme_combo.setObjectName("theme_combo")
        self.theme_combo.addItem("Dark", ThemeMode.OLED_STEALTH)
        self.theme_combo.addItem("Light", ThemeMode.CLEAN_LIGHT)
        active_theme_index = self.theme_combo.findData(self.theme_manager.mode)
        if active_theme_index >= 0:
            self.theme_combo.setCurrentIndex(active_theme_index)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        status_layout.addWidget(self.theme_combo)

        header_layout.addWidget(status_controls)

        return header_widget

    def _build_sidebar(self) -> QWidget:
        """Create the sidebar containing navigation buttons."""
        sidebar_widget = QWidget(self)
        sidebar_widget.setObjectName("sidebar")
        sidebar_layout = QVBoxLayout(sidebar_widget)
        sidebar_layout.setContentsMargins(8, 12, 8, 12)
        sidebar_layout.setSpacing(4)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        nav_items = [
            ("Overview", 0),
            ("Sensors", 1),
            ("Processes", 2),
            ("Alerts", 3),
            ("AI Studio", 4),
            ("Settings", 5),
        ]

        self.nav_buttons: list[QPushButton] = []
        for label, idx in nav_items:
            btn = QPushButton(label)
            btn.setProperty("class", "nav_button")
            btn.setCheckable(True)
            if idx == 0:
                btn.setChecked(True)
            btn.clicked.connect(lambda _, index=idx: self._switch_view(index))
            self.nav_group.addButton(btn, idx)
            self.nav_buttons.append(btn)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()
        return sidebar_widget

    def _connect_signals(self) -> None:
        """Connect TelemetryBridge signals to header indicators."""
        self.bridge.cache_health_changed.connect(self._on_cache_health)
        self.bridge.active_alerts_count_changed.connect(self._on_alerts_count)

    def _switch_view(self, index: int) -> None:
        """Switch active stacked view."""
        self.stack.setCurrentIndex(index)

    def _on_alerts_count(self, count: int) -> None:
        """Update active alerts count indicator badge."""
        if count > 0:
            self.alert_badge.setText(f"{count} Active Alert{'s' if count > 1 else ''}")
            self.alert_badge.setProperty("active", True)
        else:
            self.alert_badge.setText("0 Alerts")
            self.alert_badge.setProperty("active", False)
        self.alert_badge.style().unpolish(self.alert_badge)
        self.alert_badge.style().polish(self.alert_badge)

    def _on_cache_health(self, health: CacheHealth) -> None:
        """Update cache capacity and fill metrics in header."""
        text = f"Cache: {health.size}/{health.max_size}"
        if health.size and health.age_s > 2.0:
            text += f" · Stale ({health.age_s:.0f}s)"
        self.cache_badge.setText(text)

    def _on_theme_changed(self, index: int) -> None:
        """Apply newly selected theme stylesheet."""
        mode: ThemeMode = self.theme_combo.currentData()
        stylesheet = self.theme_manager.set_theme(mode)
        self.setStyleSheet(stylesheet)
        self.overview_view.apply_theme(self.theme_manager.tokens)


def run_gui(
    cache: RollingCache,
    dispatcher: AlertDispatcher | None = None,
    refresh_rate: float = 1.0,
    theme_mode: ThemeMode = ThemeMode.OLED_STEALTH,
) -> int:
    """Launch the PC Diagnostic Qt Desktop Application."""
    if not PYSIDE6_AVAILABLE:
        logger.error("PySide6 is not installed. Cannot start GUI.")
        return 1

    app = cast(QApplication | None, QApplication.instance()) or QApplication(sys.argv)
    app.setApplicationName("PC Diagnostic")

    instance_guard = SingleInstanceGuard(application_instance_key())
    if not instance_guard.acquire():
        logger.info("PC Diagnostic is already running; activated existing window")
        return 0

    theme_manager = ThemeManager(theme_mode)
    bridge = TelemetryBridge(cache, dispatcher)
    window = MainWindow(bridge, theme_manager)
    instance_guard.activation_requested.connect(window.tray_manager.open_dashboard)

    bridge.start(interval_ms=max(100, int(refresh_rate * 1000)))
    tray_started = window.tray_manager.start()
    app.setQuitOnLastWindowClosed(not tray_started)
    window.show()

    try:
        return app.exec()
    finally:
        bridge.stop()
        window.diagnostics_view.wait_for_shutdown()
        window.settings_view.wait_for_shutdown()
        instance_guard.close()
