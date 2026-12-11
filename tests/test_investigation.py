import pytest

from pc_diagnostic.cache import RollingCache
from pc_diagnostic.diagnostics.investigation import investigation
from pc_diagnostic.models import MetricReading, MetricUnit, Snapshot


@pytest.mark.parametrize("cpu,temp", [(40, -1), (92, -1), (40, 84), (92, 84)])
def test_routes_and_time_window(cpu, temp):
    cache = RollingCache()
    for timestamp, load, heat in [(1, 99, 100), (70, 40, 62), (71, cpu, temp)]:
        cache.push(
            Snapshot(
                timestamp,
                [
                    MetricReading(
                        "cpu.utilization.total", load, MetricUnit.PERCENT, "test"
                    ),
                    MetricReading(
                        "system.temperature.cpu", heat, MetricUnit.CELSIUS, "test"
                    ),
                ],
            )
        )
    result = investigation.invoke(
        {
            "evidence": {
                "cpu_util": cpu,
                "cpu_temp": temp,
                "top_cpu_procs": [{"name": "compiler", "cpu": 85}],
            },
            "history": cache.recent(),
            "findings": [],
        }
    )
    findings = " ".join(result["findings"])
    assert ("1 of 2" in findings) == (cpu == 92)
    assert ("compiler" in findings) == (cpu == 92)
    assert ("62.0 to 84.0" in findings) == (temp == 84)
