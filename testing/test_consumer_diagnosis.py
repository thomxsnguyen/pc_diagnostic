"""Exercise the consumer report through the real diagnosis button, without a provider."""

import os
import time
from pathlib import Path

import pytest
from desktop_fixture import make_window
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from pc_diagnostic.models import MetricReading, MetricUnit, Snapshot


@pytest.mark.parametrize(
    "cpu,ram,temp,disk,expected,case",
    [
        (35, 42, 55, 50, "HEALTHY", "normal"),
        (35, 95, 55, 50, "High RAM", "memory"),
        (35, 42, 92, 50, "High Operating Temperature", "thermal"),
        (95, 95, 92, 50, "CRITICAL", "combined"),
        (35, 42, 55, 99.9, "CRITICAL", "disk"),
        (35, 42, -273, 50, "unavailable", "sensor"),
    ],
)
def test_consumer_report(
    qtbot, monkeypatch, tmp_path, cpu, ram, temp, disk, expected, case
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pc_diagnostic.diagnostics.crew.CREWAI_AVAILABLE", False)
    window, bridge, timer = make_window()
    qtbot.addWidget(window)
    timer.stop()
    try:
        bridge.cache.push(
            Snapshot(
                time.time(),
                [
                    MetricReading(
                        "cpu.utilization.total", cpu, MetricUnit.PERCENT, "QA"
                    ),
                    MetricReading("memory.utilization", ram, MetricUnit.PERCENT, "QA"),
                    MetricReading(
                        "disk.usage.percent",
                        disk,
                        MetricUnit.PERCENT,
                        "QA",
                        {"mountpoint": "/"},
                    ),
                    MetricReading(
                        "system.temperature.cpu", temp, MetricUnit.CELSIUS, "QA"
                    ),
                ],
            )
        )
        window.show()
        view = window.diagnostics_view
        from test_desktop import click

        click(window, "AI Studio")
        QTest.mouseClick(view.run_button, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(view.save_pdf_button.isEnabled, timeout=15000)
        assert view.report_view.isVisible()
        if os.getenv("PCQA_REPORT_CAPTURE") == "1":
            folder = Path(__file__).resolve().parent / "screenshots"
            assert window.grab().save(str(folder / f"consumer-{case}-retest.png"))
        report = view.report_view.toPlainText()
        if case == "disk":
            assert "99.9%" in report and "storage settings" in report
            assert view.health_badge.text() == "Health 50%"
            assert "No action required" not in report
        if case == "sensor":
            assert "-273" not in report
            assert "| CPU temperature | Unavailable |" in view._report_markdown
        assert expected.lower() in report.lower()
    finally:
        bridge.stop()


def test_live_alert_journey(qtbot, monkeypatch, tmp_path):
    """One GUI session observes a spike, recovery, persistent load, and recovery."""
    from pc_diagnostic.alerts.models import IncidentState
    from test_desktop import click

    monkeypatch.chdir(tmp_path)
    window, bridge, timer = make_window()
    qtbot.addWidget(window)
    timer.stop()
    window.show()
    try:
        click(window, "Alerts")

        def publish(cpu, ram):
            bridge.cache.push(
                Snapshot(
                    time.time(),
                    [
                        MetricReading(
                            "cpu.utilization.total", cpu, MetricUnit.PERCENT, "QA"
                        ),
                        MetricReading(
                            "memory.utilization", ram, MetricUnit.PERCENT, "QA"
                        ),
                    ],
                )
            )
            bridge._on_tick()

        publish(95, 40)
        publish(40, 40)
        assert bridge.evaluator.incidents["high_cpu"].state == IncidentState.NORMAL
        for _ in range(7):
            publish(95, 95)
            qtbot.wait(850)
        for key in ("high_cpu", "high_memory"):
            assert bridge.evaluator.incidents[key].state == IncidentState.FIRING
        publish(40, 40)
        for key in ("high_cpu", "high_memory"):
            assert bridge.evaluator.incidents[key].state == IncidentState.NORMAL
    finally:
        bridge.stop()


def test_single_stale_cpu_sample_cannot_confirm_load(qtbot):
    from pc_diagnostic.alerts.models import IncidentState
    from pc_diagnostic.cache import RollingCache
    from pc_diagnostic.gui.bridge import TelemetryBridge

    cache = RollingCache()
    cache.push(
        Snapshot(
            time.time(),
            [MetricReading("cpu.utilization.total", 95, MetricUnit.PERCENT, "QA")],
        )
    )
    bridge = TelemetryBridge(cache)
    bridge._on_tick()
    qtbot.wait(5100)
    bridge._on_tick()
    assert bridge.evaluator.incidents["high_cpu"].state != IncidentState.FIRING


def test_report_does_not_confirm_unsampled_temperature(monkeypatch):
    from pc_diagnostic.credentials import AIProvider
    from pc_diagnostic.diagnostics.crew import run_diagnosis
    from tests.test_diagnostic_credentials import (
        FakeCrew,
        StubCredentialService,
        _install_fake_crewai,
    )

    class InaccurateProvider(FakeCrew):
        def kickoff(self):
            return "# PC Diagnostic Report\n\nConfirmed GPU temperature: 113 °C"

    _install_fake_crewai(monkeypatch, InaccurateProvider("OPENAI_API_KEY", "test"))
    report = run_diagnosis(
        {"cpu_util": 35, "ram_util": 42, "gpu_temp": -1},
        AIProvider.OPENAI,
        StubCredentialService("test"),
    )
    assert "113 °C" not in report


@pytest.mark.parametrize(
    "temperature,case",
    [
        (None, "missing-thermal"),
        (79.9, "thermal-below"),
        (80, "thermal-boundary"),
        (80.1, "thermal-above"),
    ],
)
def test_thermal_evidence_agrees_with_report(
    qtbot, monkeypatch, tmp_path, temperature, case
):
    from test_desktop import click

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pc_diagnostic.diagnostics.crew.CREWAI_AVAILABLE", False)
    window, bridge, timer = make_window()
    qtbot.addWidget(window)
    timer.stop()
    try:
        rows = [
            MetricReading("cpu.utilization.total", 25, MetricUnit.PERCENT, "QA"),
            MetricReading("memory.utilization", 40, MetricUnit.PERCENT, "QA"),
        ]
        if temperature is not None:
            rows.append(
                MetricReading(
                    "system.temperature.cpu", temperature, MetricUnit.CELSIUS, "QA"
                )
            )
        bridge.cache.push(Snapshot(time.time(), rows))
        window.show()
        click(window, "AI Studio")
        view = window.diagnostics_view
        QTest.mouseClick(view.run_button, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(view.save_pdf_button.isEnabled, timeout=15000)
        if os.getenv("PCQA_REPORT_CAPTURE") == "1":
            path = Path(__file__).resolve().parent / "screenshots" / f"{case}-fixed.png"
            assert window.grab().save(str(path))
        tree = view.evidence_tree
        status = next(
            item.text(1)
            for group in range(tree.topLevelItemCount())
            for item in (
                tree.topLevelItem(group).child(i)
                for i in range(tree.topLevelItem(group).childCount())
            )
            if item.text(0) == "High temperature"
        )
        if temperature is None:
            assert status.lower() in {"unknown", "unavailable", "insufficient data"}
        else:
            assert (status == "Detected") == (temperature >= 80)
            assert (
                "temperature samples" in view._report_markdown
                or "CPU temperature went" in view._report_markdown
            ) == (temperature >= 80)
            assert (status == "Detected") == (
                "High Operating Temperature" in view._report_markdown
            )
    finally:
        bridge.stop()
