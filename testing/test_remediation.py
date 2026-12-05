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
        rows = [] if value is None else [MetricReading("cpu", value, MetricUnit.PERCENT, "QA")]
        evaluator.evaluate(Snapshot(t, rows), 0, t)
    sample(0, 90)
    sample(4, None)
    sample(6, 90)
    assert evaluator.incidents["cpu"].state == IncidentState.PENDING


@pytest.mark.parametrize("response", [None, "   "])
def test_empty_model_response_uses_local_report(monkeypatch, response):
    from tests.test_diagnostic_credentials import FakeCrew, StubCredentialService, _install_fake_crewai
    from pc_diagnostic.credentials import AIProvider
    from pc_diagnostic.diagnostics.crew import run_diagnosis
    crew = FakeCrew("OPENAI_API_KEY", "qa")
    monkeypatch.setattr(crew, "kickoff", lambda: response)
    _install_fake_crewai(monkeypatch, crew)
    assert "Local rules" in run_diagnosis({}, AIProvider.OPENAI, StubCredentialService("qa"))


def test_startup_defers_optional_ai_sdk():
    import subprocess
    import sys
    subprocess.run([sys.executable, "-c",
                    "import sys; import pc_diagnostic.gui.app; assert 'crewai' not in sys.modules"],
                   check=True)


def test_missing_gauges(qtbot):
    from pc_diagnostic.gui.views.overview_view import OverviewView
    view = OverviewView(TelemetryBridge(RollingCache()))
    qtbot.addWidget(view)
    view._on_snapshot(Snapshot(1, [MetricReading("cpu.utilization.total", 0, MetricUnit.PERCENT, "QA")]))
    assert view.cpu_gauge.value == 0
    assert view.thermal_gauge.value is None
    view._on_snapshot(Snapshot(2, []))
    assert view.cpu_gauge.value is None


def test_process_banner_uses_largest_and_clears(qtbot):
    from pc_diagnostic.gui.views.processes_view import ProcessesView
    view = ProcessesView(TelemetryBridge(RollingCache()))
    qtbot.addWidget(view)
    readings = [MetricReading("process.memory.used", size, MetricUnit.BYTES, "QA",
                              {"name": name, "type": "mem_top"})
                for size, name in [(9000000, "QA large"), (1000, "QA small")]]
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
