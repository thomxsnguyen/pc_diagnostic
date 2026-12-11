"""Investigate triggered signals using recent observations from the same host."""

from math import isfinite
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from pc_diagnostic.models import (
    MetricUnit,
    Snapshot,
    high_temperature,
    valid_temperature,
)

THERMAL_METRICS = {
    "cpu_temp": (
        "system.temperature.cpu",
        "thermal.cpu_temp",
        "thermal.cpu.temp",
        "thermal.cpu.package_temp",
    ),
    "gpu_temp": ("system.temperature.gpu", "thermal.gpu_temp", "thermal.gpu.temp"),
}


class Investigation(TypedDict):
    evidence: dict[str, Any]
    history: list[Snapshot]
    findings: list[str]


def observations(state: Investigation, names: tuple[str, ...]) -> list[float]:
    values = []
    for snapshot in state["history"]:
        readings = {
            r.metric: r.value
            for r in snapshot.readings
            if r.metric in names
            and (r.unit != MetricUnit.CELSIUS or valid_temperature(r.value))
        }
        for name in names:
            value = readings.get(name)
            if value is not None and isfinite(value) and value >= 0:
                values.append(value)
                break
    return values


def thermal_route(state: Investigation) -> str:
    if high_temperature(*(state["evidence"].get(key, -1) for key in THERMAL_METRICS)):
        return "thermal"
    return END


def initial_route(state: Investigation) -> str:
    if state["evidence"].get("cpu_util", -1) > 85:
        return "cpu"
    return thermal_route(state)


def cpu(state: Investigation) -> dict[str, list[str]]:
    values = observations(state, ("cpu.utilization.total",))
    findings = list(state["findings"])
    if len(values) >= 2:
        high = sum(value > 85 for value in values)
        findings.append(f"CPU exceeded 85% in {high} of {len(values)} recent readings.")
    else:
        findings.append(
            "More CPU samples are needed to distinguish a spike from sustained load."
        )
    processes = state["evidence"].get("top_cpu_procs", [])
    if processes:
        busiest = max(processes, key=lambda p: p["cpu"])
        findings.append(
            f"Highest CPU usage in the latest process sample: {busiest['name']} "
            f"({busiest['cpu']:.1f}%)."
        )
    return {"findings": findings}


def thermal(state: Investigation) -> dict[str, list[str]]:
    findings = list(state["findings"])
    for key, names in THERMAL_METRICS.items():
        if not high_temperature(state["evidence"].get(key, -1)):
            continue
        label = key[:3].upper()
        values = observations(state, names)
        if len(values) < 2:
            findings.append(
                f"More {label} temperature samples are needed to assess a trend."
            )
        else:
            findings.append(
                f"{label} temperature went from {values[0]:.1f} to "
                f"{values[-1]:.1f} °C across {len(values)} recent readings "
                f"(peak {max(values):.1f} °C)."
            )
    return {"findings": findings}


builder = StateGraph(Investigation)
builder.add_node("cpu", cpu)
builder.add_node("thermal", thermal)
builder.add_conditional_edges(START, initial_route, ["cpu", "thermal", END])
builder.add_conditional_edges("cpu", thermal_route, ["thermal", END])
builder.add_edge("thermal", END)
investigation = builder.compile()
