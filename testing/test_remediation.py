import pytest

from pc_diagnostic.alerts.evaluator import AlertEvaluator
from pc_diagnostic.alerts.models import AlertRule, IncidentState
from pc_diagnostic.cache import RollingCache
from pc_diagnostic.diagnostics.crew import LocalDiagnosticAnalyzer
from pc_diagnostic.gui.bridge import TelemetryBridge
from pc_diagnostic.gui.views.diagnostics_view import build_evidence_packet
from pc_diagnostic.models import MetricReading, MetricUnit, Snapshot


def test_no_utilization_is_inconclusive():
    evidence = build_evidence_packet(Snapshot(timestamp=1, readings=[]))
    report = LocalDiagnosticAnalyzer().analyze(evidence)
    assert "INSUFFICIENT DATA" in report
    assert "| CPU utilization | Unavailable |" in report


def test_duplicate_tick_preserves_health_without_replaying_sample():
    cache = RollingCache()
    bridge = TelemetryBridge(cache)
    samples, health = [], []
    bridge.snapshot_updated.connect(samples.append)
    bridge.cache_health_changed.connect(health.append)
    cache.push(Snapshot(timestamp=1, readings=[]))
    bridge._on_tick()
    bridge._on_tick()
    assert len(samples) == 1 and len(health) == 2


def test_missing_reading_interrupts_debounce():
    evaluator = AlertEvaluator([AlertRule("cpu", "cpu", "gt", 80, 5, 5, 30)])

    def sample(t, value):
        rows = (
            []
            if value is None
            else [MetricReading("cpu", value, MetricUnit.PERCENT, "QA")]
        )
        evaluator.evaluate(Snapshot(t, rows), 0, t)

    sample(0, 90)
    sample(4, None)
    sample(6, 90)
    assert evaluator.incidents["cpu"].state == IncidentState.PENDING


@pytest.mark.parametrize("response", [None, "   "])
def test_empty_model_response_uses_local_report(monkeypatch, response):
    from pc_diagnostic.credentials import AIProvider
    from pc_diagnostic.diagnostics.crew import run_diagnosis
    from tests.test_diagnostic_credentials import (
        FakeCrew,
        StubCredentialService,
        _install_fake_crewai,
    )

    crew = FakeCrew("OPENAI_API_KEY", "qa")
    monkeypatch.setattr(crew, "kickoff", lambda: response)
    _install_fake_crewai(monkeypatch, crew)
    assert "Local rules" in run_diagnosis(
        {}, AIProvider.OPENAI, StubCredentialService("qa")
    )


def test_startup_defers_optional_ai_sdk():
    import subprocess
    import sys

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import pc_diagnostic.gui.app; "
            "assert 'crewai' not in sys.modules",
        ],
        check=True,
    )


def test_missing_gauges(qtbot):
    from pc_diagnostic.gui.views.overview_view import OverviewView

    view = OverviewView(TelemetryBridge(RollingCache()))
    qtbot.addWidget(view)
    view._on_snapshot(
        Snapshot(
            1, [MetricReading("cpu.utilization.total", 0, MetricUnit.PERCENT, "QA")]
        )
    )
    assert view.cpu_gauge.value == 0
    assert view.thermal_gauge.value is None
    view._on_snapshot(Snapshot(2, []))
    assert view.cpu_gauge.value is None


def test_process_banner_uses_largest_and_clears(qtbot):
    from pc_diagnostic.gui.views.processes_view import ProcessesView

    view = ProcessesView(TelemetryBridge(RollingCache()))
    qtbot.addWidget(view)
    readings = [
        MetricReading(
            "process.memory.used",
            size,
            MetricUnit.BYTES,
            "QA",
            {"name": name, "type": "mem_top"},
        )
        for size, name in [(9000000, "QA large"), (1000, "QA small")]
    ]
    view._on_snapshot(Snapshot(1, readings))
    assert "QA large" in view.lbl_top_mem.text()
    view._on_snapshot(Snapshot(2, []))
    assert view.lbl_top_mem.text() == "—"


def test_hidden_process_page_does_not_scan(qtbot, monkeypatch):
    import psutil

    from pc_diagnostic.gui.views.processes_view import ProcessesView

    calls = []
    monkeypatch.setattr(psutil, "process_iter", lambda *args: calls.append(True) or [])
    view = ProcessesView(TelemetryBridge(RollingCache()))
    qtbot.addWidget(view)
    qtbot.wait(2200)
    assert not calls


def test_quit_during_diagnosis(tmp_path):
    """Use a subprocess so a native QThread teardown failure stays isolated."""
    import os
    import subprocess
    import sys
    from textwrap import dedent

    script = dedent("""
        import time
        from pathlib import Path
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        from pc_diagnostic.cache import RollingCache
        from pc_diagnostic.models import Snapshot
        from pc_diagnostic.gui.app import MainWindow, run_gui
        app = QApplication([])
        cache = RollingCache()
        cache.push(Snapshot(time.time(), []))
        def diagnose(packet):
            time.sleep(.25)
            Path("finished").touch()
            return "# QA report"
        def begin():
            window = next(w for w in app.topLevelWidgets() if isinstance(w, MainWindow))
            window.diagnostics_view._diagnosis_runner = diagnose
            window.diagnostics_view.start_diagnosis()
            QTimer.singleShot(20, app.quit)
        QTimer.singleShot(100, begin)
        assert run_gui(cache) == 0
        assert Path("finished").exists()
    """)
    subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        check=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        timeout=10,
    )


def test_thermal_dropout_preserves_history_and_excludes_rpm(qtbot):
    from pc_diagnostic.gui.components.thermal_matrix import ThermalMatrixWidget

    matrix = ThermalMatrixWidget()
    qtbot.addWidget(matrix)
    matrix.update_snapshot(
        Snapshot(1, [MetricReading("thermal.cpu.temp", 76, MetricUnit.CELSIUS, "QA")])
    )
    matrix.update_snapshot(
        Snapshot(2, [MetricReading("thermal.fan_speed", 1400, MetricUnit.RPM, "QA")])
    )
    assert matrix.table.rowCount() == 1
    assert matrix.table.item(0, 2).text() == "Unavailable"
    assert "76" in matrix.table.item(0, 4).text()


def test_history_gaps_do_not_become_zero(qtbot):
    from pc_diagnostic.gui.components.timeseries_chart import TimeSeriesChart

    chart = TimeSeriesChart()
    qtbot.addWidget(chart)
    chart.update_from_snapshot(Snapshot(1, []))
    assert chart._series["disk.io.read_bytes"]["values"][-1] is None
    chart.update_from_snapshot(
        Snapshot(2, [MetricReading("disk.io.read_bytes", 0, MetricUnit.BYTES, "QA")])
    )
    assert chart._series["disk.io.read_bytes"]["values"][-1] == 0
