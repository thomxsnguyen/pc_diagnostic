import pytest

from pc_diagnostic.diagnostics.crew import LocalDiagnosticAnalyzer
from pc_diagnostic.diagnostics.storage import system_disk_percent
from pc_diagnostic.models import MetricReading, MetricUnit, Snapshot


@pytest.mark.parametrize(
    ("percent", "status"),
    [
        (94.9, "HEALTHY"),
        (95, "WARNING"),
        (98.9, "WARNING"),
        (99, "CRITICAL"),
    ],
)
def test_storage_thresholds(percent, status):
    report = LocalDiagnosticAnalyzer().analyze(
        {"cpu_util": 25, "ram_util": 30, "disk_util": percent}
    )
    assert f"**Overall System Status**: {status}" in report


@pytest.mark.parametrize(
    ("volumes", "expected"),
    [
        ([("/Volumes/Backup", 100)], -1),
        ([("/", 4), ("/System/Volumes/Data", 99)], 99),
        ([("D:\\", 100), ("C:\\", 50)], 50),
        ([("/", float("nan"))], -1),
    ],
)
def test_selects_system_volume(monkeypatch, volumes, expected):
    monkeypatch.setenv("SystemDrive", "C:")
    snapshot = Snapshot(
        1,
        [
            MetricReading(
                "disk.usage.percent",
                value,
                MetricUnit.PERCENT,
                "test",
                {"mountpoint": mount},
            )
            for mount, value in volumes
        ],
    )
    assert system_disk_percent(snapshot) == expected
