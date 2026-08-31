from __future__ import annotations

from typing import Any

import pytest

from pc_diagnostic.alerts.models import AlertRule, Incident, IncidentState
from pc_diagnostic.cache import RollingCache
from pc_diagnostic.gui.app import MainWindow
from pc_diagnostic.gui.bridge import PYSIDE6_AVAILABLE, TelemetryBridge
from pc_diagnostic.gui.tray import MiniHud, TrayManager
from pc_diagnostic.models import MetricReading, MetricUnit, Snapshot

pytestmark = pytest.mark.skipif(not PYSIDE6_AVAILABLE, reason="PySide6 not installed")

if PYSIDE6_AVAILABLE:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QImage


def _snapshot() -> Snapshot:
    return Snapshot(
        timestamp=10.0,
        readings=[
            MetricReading(
                "cpu.utilization.total", 42.0, MetricUnit.PERCENT, "test"
            ),
            MetricReading("memory.utilization", 61.0, MetricUnit.PERCENT, "test"),
            MetricReading(
                "system.temperature.cpu", 73.0, MetricUnit.CELSIUS, "test"
            ),
            MetricReading(
                "process.cpu_percent",
                25.0,
                MetricUnit.PERCENT,
                "test",
                {"name": "renderer", "pid": "12", "type": "cpu_top"},
            ),
        ],
    )


def test_mini_hud_displays_metrics_and_missing_gpu_as_na(qtbot: Any) -> None:
    bridge = TelemetryBridge(RollingCache())
    hud = MiniHud(bridge)
    qtbot.addWidget(hud)

    hud.update_snapshot(_snapshot())

    assert hud.cpu_label.text() == "CPU  42%"
    assert hud.ram_label.text() == "RAM  61%"
    assert hud.gpu_label.text() == "GPU  N/A"
    assert hud.temp_label.text() == "TEMP 73°C"
    assert "renderer" in hud.process_label.text()


def test_mini_hud_uses_translucent_app_surface(qtbot: Any) -> None:
    hud = MiniHud(TelemetryBridge(RollingCache()))
    qtbot.addWidget(hud)

    assert hud.objectName() == "mini_hud"
    assert hud.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    image = QImage(hud.size(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(0, 0, 0, 0))
    hud.render(image)
    surface = image.pixelColor(8, hud.height() // 2)

    assert surface.red() == 21
    assert surface.green() == 23
    assert surface.blue() == 27
    assert surface.alpha() == 218


def test_mini_hud_minimize_control(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    hud = MiniHud(TelemetryBridge(RollingCache()))
    qtbot.addWidget(hud)
    minimized: list[bool] = []
    monkeypatch.setattr(hud, "showMinimized", lambda: minimized.append(True))

    qtbot.mouseClick(hud.minimize_button, Qt.MouseButton.LeftButton)

    assert minimized == [True]
    assert hud.minimize_button.toolTip() == "Minimize mini HUD"
    assert hud.minimize_button.accessibleName() == "Minimize mini HUD"


def test_menu_bar_metric_tab_is_readable_and_transparent() -> None:
    icon = TrayManager._render_metric_icon("RAM", "88%")
    image = icon.pixmap(48, 44).toImage()

    assert image.pixelColor(0, 0).alpha() == 0
    assert any(
        image.pixelColor(x, y).alpha() > 0
        for y in range(image.height())
        for x in range(image.width())
    )


def test_tray_menu_actions_and_diagnosis_route(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    bridge = TelemetryBridge(RollingCache())
    window = MainWindow(bridge)
    qtbot.addWidget(window)
    manager = window.tray_manager
    assert tuple(manager.metric_tray_icons) == ("CPU", "RAM", "GPU", "TEMP")
    manager._on_snapshot(_snapshot())
    assert manager.metric_tray_icons["CPU"].toolTip().endswith("CPU 42%")
    assert manager.metric_tray_icons["RAM"].toolTip().endswith("RAM 61%")
    assert manager.metric_tray_icons["GPU"].toolTip().endswith("GPU N/A")
    assert manager.metric_tray_icons["TEMP"].toolTip().endswith("TEMP 73°")
    actions = [action.text() for action in manager.menu.actions() if action.text()]
    assert actions == [
        "Open Dashboard",
        "Toggle Mini HUD",
        "Run AI Diagnosis",
        "Quit",
    ]

    called: list[bool] = []
    monkeypatch.setattr(
        window.diagnostics_view, "start_diagnosis", lambda: called.append(True)
    )
    manager.run_diagnosis()

    assert window.stack.currentIndex() == 4
    assert window.nav_buttons[4].isChecked()
    assert called == [True]


def test_firing_alert_uses_tray_notification(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    bridge = TelemetryBridge(RollingCache())
    window = MainWindow(bridge)
    qtbot.addWidget(window)
    manager = window.tray_manager
    messages: list[tuple[Any, ...]] = []
    monkeypatch.setattr(manager.tray_icon, "isVisible", lambda: True)
    monkeypatch.setattr(
        manager.tray_icon, "showMessage", lambda *args: messages.append(args)
    )
    rule = AlertRule("high_cpu", "cpu", "gt", 90.0, 1.0, 5.0, 30.0)

    manager._on_alert(Incident(rule, IncidentState.FIRING, value=96.0))
    manager._on_alert(Incident(rule, IncidentState.PENDING, value=91.0))

    assert len(messages) == 1
    assert "high_cpu" in messages[0][1]
