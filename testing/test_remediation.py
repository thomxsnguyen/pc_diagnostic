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
