# AI Diagnostics System

The diagnostics module provides on-demand system analysis that examines a snapshot
of telemetry data and produces a structured markdown report with findings and
actionable recommendations.

Defined in `src/pc_diagnostic/diagnostics/crew.py`.

---

## Dual-Mode Design

The app analyzes the snapshot and recent observations locally. It renders measurements, severity, findings and suggested actions from that evidence. Critical system disk usage takes the local path immediately. For other cases an optional configured AI provider can prioritize an action. Offline runs use the local ordering.

---

## Evidence Packet

Both backends receive the same `dict[str, Any]` evidence packet built by the
dashboard from the latest cache snapshot:

| Key                | Type               | Content                          |
|--------------------|--------------------|----------------------------------|
| `cpu_model`        | `str`              | Processor brand string           |
| `cpu_util`         | `float`            | Overall CPU percentage           |
| `ram_util`         | `float`            | Overall RAM percentage           |
| `ram_used_str`     | `str`              | Human-readable used RAM          |
| `cpu_temp`         | `float`            | CPU temperature (-1 if N/A)      |
| `gpu_temp`         | `float`            | GPU temperature (-1 if N/A)      |
| `fan_speed`        | `float`            | Fan RPM (-1 if N/A)              |
| `top_cpu_procs`    | `list[dict]`       | Top 5 processes by CPU           |
| `top_mem_procs`    | `list[dict]`       | Top 5 processes by memory        |
| `active_incidents` | `list[dict]`       | Currently firing alert incidents |

---

## CrewAI Backend

A single CrewAI agent receives the sampled evidence and a numbered list of locally generated actions. It returns a JSON object with an integer `first_action`. The app validates the index, moves that action to the top, and renders the report locally. Invalid output or a provider failure preserves the local report. Measurements and actions shown to the user always come from the diagnostic engine.

---

## Local Diagnostic Analyzer

The `LocalDiagnosticAnalyzer` is a deterministic rule engine that evaluates
thresholds and generates a report:

### Rule Checks

| Check              | Threshold | Trigger                                    |
|--------------------|-----------|--------------------------------------------|
| High CPU           | >85%      | Identifies top CPU process, suggests termination |
| High RAM           | >85%      | Identifies top memory process, suggests closing apps |
| High Temperature   | >80°C     | Recommends airflow check, dust cleaning    |
| Active Alerts      | Any firing| Links to specific alert rule violations    |

### Report Structure

```markdown
# PC Diagnostic Analysis Report

**Overall System Status**: HEALTHY / WARNING / CRITICAL

## System Telemetry Summary
- CPU Model, utilization, memory, temps, fan speed

## Diagnostics & Anomalies
- List of identified issues (or "no anomalies")

## Actionable Recommendations
- Specific steps to resolve each issue (or "no action required")
```

### Status Classification

| Condition              | Status     |
|------------------------|------------|
| 0 issues               | HEALTHY    |
| 1 issue                | WARNING    |
| 2+ issues              | CRITICAL   |

---

## Integration with Dashboard

The diagnostics system is triggered by pressing `d` in the dashboard:

1. Dashboard calls `trigger_background_diagnosis()`
2. A 10-second cooldown prevents spamming
3. Evidence packet is built from `cache.latest()`
4. `run_diagnosis()` runs in a background daemon thread
5. The report text is stored in `self.diagnosis_text`
6. Dashboard renders it as a full-screen markdown overlay
7. Any key press dismisses the overlay

If the diagnosis fails for any reason, an error message is displayed in the
overlay rather than crashing.
