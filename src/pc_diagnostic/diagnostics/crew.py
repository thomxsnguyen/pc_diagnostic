import json
import logging
import os
from datetime import datetime
from importlib.util import find_spec
from typing import Any, Protocol

from pc_diagnostic.credentials import (
    PROVIDER_CREDENTIALS,
    AIProvider,
    CredentialService,
    CredentialStorageUnavailableError,
)
from pc_diagnostic.diagnostics.storage import (
    DISK_CRITICAL_PERCENT,
    DISK_WARNING_PERCENT,
)
from pc_diagnostic.models import high_temperature, valid_temperature

logger = logging.getLogger(__name__)


class CredentialTokenResolver(Protocol):
    """Credential lookup boundary used by the diagnostic entry point."""

    def get_token(self, provider: AIProvider) -> str | None: ...


CREWAI_AVAILABLE = find_spec("crewai") is not None


def _percent(value: float) -> str:
    return f"{value:.1f}%" if value >= 0 else "Unavailable"


class LocalDiagnosticAnalyzer:
    """Fallback local diagnostic analyzer when AI/CrewAI are unavailable."""

    def analyze(self, evidence: dict[str, Any]) -> str:
        cpu_util = evidence.get("cpu_util", -1.0)
        ram_util = evidence.get("ram_util", -1.0)
        cpu_temp = evidence.get("cpu_temp", -1.0)
        gpu_temp = evidence.get("gpu_temp", -1.0)
        active_incidents = evidence.get("active_incidents", [])
        top_cpu_procs = evidence.get("top_cpu_procs", [])
        top_mem_procs = evidence.get("top_mem_procs", [])

        issues = []
        recommendations = []

        disk = evidence.get("disk_util", -1.0)
        critical_disk = disk >= DISK_CRITICAL_PERCENT
        if disk >= DISK_WARNING_PERCENT:
            issues.append(f"**Low disk space**: The system disk is {disk:.1f}% full.")
            recommendations.append(
                "Open system storage settings and review large files or unused apps. "
                "Back up important files before freeing space, then rerun diagnosis."
            )

        # 1. Evaluate CPU utilization
        if cpu_util > 85.0:
            issues.append(f"**High CPU Load**: Total CPU is at {cpu_util:.1f}%.")
            if top_cpu_procs:
                top_p = top_cpu_procs[0]
                recommendations.append(
                    f"Highest sampled CPU usage: '{top_p['name']}' "
                    f"(PID {top_p['pid']}) is using {top_p['cpu']:.1f}% CPU. "
                    "Check whether this work is expected and compare another sample."
                )
            else:
                recommendations.append(
                    "High CPU load detected. Check for busy background services."
                )

        # 2. Evaluate RAM utilization
        if ram_util > 85.0:
            issues.append(
                f"**High RAM Utilization**: Total RAM is {ram_util:.1f}% used."
            )
            if top_mem_procs:
                top_m = top_mem_procs[0]
                recommendations.append(
                    f"Largest sampled memory consumer: '{top_m['name']}' "
                    f"(PID {top_m['pid']}) is using {top_m['mem_str']} RAM. "
                    "Check whether its memory use persists after the workload ends."
                )
            else:
                recommendations.append(
                    "Memory pressure is high. Close unused processes to free up RAM."
                )

        # 3. Evaluate Thermals
        max_t = max(
            (t for t in (cpu_temp, gpu_temp) if valid_temperature(t)), default=-1
        )
        if high_temperature(max_t):
            issues.append(
                "**High Operating Temperature**: "
                f"Thermal sensors report up to {max_t:.1f}°C."
            )
            recommendations.append(
                "System is running hot. Check airflow vents, clean dust "
                "from fans, or reduce high-intensity computations."
            )

        # 4. Evaluate Active Alerts
        if active_incidents:
            for inc in active_incidents:
                issues.append(
                    f"**Active Alert ({inc['rule_id']})**: "
                    "The monitor reports that this rule is firing."
                )
                recommendations.append(
                    "Investigate incident alert rule: "
                    f"'{inc['rule_id']}' limit violation."
                )

        # Summary Status
        status = "HEALTHY"
        # A firing rule can confirm a condition already visible in this snapshot.
        confirmed = {"high_cpu": cpu_util > 85.0, "high_memory": ram_util > 85.0}
        condition_count = len(issues) - sum(
            bool(confirmed.get(incident["rule_id"])) for incident in active_incidents
        )
        if critical_disk or condition_count >= 2:
            status = "CRITICAL"
        elif condition_count == 1:
            status = "WARNING"

        if not issues and (cpu_util < 0 or ram_util < 0):
            status = "INSUFFICIENT DATA"
            issues.append("CPU or memory utilization was unavailable in this sample.")
            recommendations.append(
                "Wait for a fresh telemetry sample and run the diagnosis again."
            )

        if status == "INSUFFICIENT DATA":
            executive_summary = (
                "This snapshot is incomplete. Overall health cannot be determined."
            )
        elif status == "HEALTHY":
            executive_summary = (
                "The available readings are within the diagnostic thresholds. "
                "Review trends if symptoms persist."
            )
        elif critical_disk:
            executive_summary = f"The system disk is nearly full ({disk:.1f}% used)."
        elif status == "WARNING":
            executive_summary = (
                "One condition requires attention. Review the finding and "
                "recommended action below to prevent performance degradation."
            )
        else:
            executive_summary = (
                "Multiple conditions require prompt attention. Address the "
                "highest-impact findings below and reassess system health."
            )

        captured_at = "Not recorded"
        try:
            captured_at = (
                datetime.fromtimestamp(float(evidence["snapshot_timestamp"]))
                .astimezone()
                .strftime("%b %d, %Y · %I:%M %p")
            )
        except (KeyError, OSError, OverflowError, TypeError, ValueError):
            pass

        # Generate a consistent report suitable for the UI and PDF export.
        report_lines = [
            "# PC Diagnostic Report",
            "",
            f"> **Overall System Status**: {status}",
            f"> **Assessment Time**: {captured_at}",
            "> **Analysis method**: Local rules",
            "",
            "## Executive Summary",
            executive_summary,
            "",
            "## System Snapshot",
            "| Metric | Current Reading |",
            "|:--|--:|",
            f"| System disk used | {_percent(disk)} |",
            f"| Processor | {evidence.get('cpu_model', 'Unknown')} |",
            f"| CPU utilization | {_percent(cpu_util)} |",
            f"| Memory utilization | {_percent(ram_util)} |",
            f"| Memory used | {evidence.get('ram_used_str', 'N/A')} |",
        ]

        for sensor, value in (("CPU", cpu_temp), ("GPU", gpu_temp)):
            reading = f"{value:.1f} °C" if valid_temperature(value) else "Unavailable"
            report_lines.append(f"| {sensor} temperature | {reading} |")
        if evidence.get("fan_speed", -1.0) != -1.0:
            report_lines.append(f"| Fan speed | {evidence.get('fan_speed'):.0f} RPM |")

        report_lines.extend(
            [
                "",
                "## Findings & Risk Assessment",
            ]
        )

        issues.extend(evidence.get("investigation", []))
        if issues:
            for index, issue in enumerate(issues, start=1):
                report_lines.append(f"{index}. {issue}")
        else:
            report_lines.append(
                "1. **No active anomalies.** No thresholds were violated; "
                "observed system parameters remain within healthy bounds."
            )

        report_lines.extend(
            [
                "",
                "## Recommended Actions",
            ]
        )

        if recommendations:
            for index, recommendation in enumerate(recommendations, start=1):
                report_lines.append(f"{index}. {recommendation}")
        else:
            report_lines.append(
                "1. **No action required.** Continue normal system operations "
                "and routine monitoring."
            )

        return "\n".join(report_lines)


def _provider_from_environment() -> AIProvider | None:
    """Preserve the existing environment-based provider detection order."""
    for provider in AIProvider:
        environment_variable = PROVIDER_CREDENTIALS[provider].environment_variable
        if os.environ.get(environment_variable):
            return provider
    return None


def _resolve_provider_token(
    provider: AIProvider,
    credential_service: CredentialTokenResolver,
) -> str | None:
    """Resolve a token from secure storage, then the existing environment."""
    try:
        stored_token = credential_service.get_token(provider)
    except CredentialStorageUnavailableError:
        logger.warning("Secure credential storage is unavailable; checking environment")
    else:
        if stored_token:
            return stored_token

    environment_variable = PROVIDER_CREDENTIALS[provider].environment_variable
    return os.environ.get(environment_variable) or None


PROVIDER_MODELS = {
    AIProvider.OPENAI: "openai/gpt-4o-mini",
    AIProvider.GEMINI: "gemini/gemini-2.5-flash",
    AIProvider.ANTHROPIC: "anthropic/claude-haiku-4-5",
}


def run_diagnosis(
    evidence_packet: dict[str, Any],
    provider: AIProvider | None = None,
    credential_service: CredentialTokenResolver | None = None,
) -> str:
    """Main entry point to execute system diagnostics.

    Resolve the selected provider from secure storage or the environment, then
    attempt CrewAI. Fall back to local analysis when no credential is available
    or the AI execution cannot complete.
    """
    from pc_diagnostic.diagnostics.investigation import investigation

    evidence_packet = evidence_packet.copy()
    for key in ("cpu_temp", "gpu_temp"):
        if not valid_temperature(evidence_packet.get(key)):
            evidence_packet[key] = -1.0
    history = evidence_packet.pop("recent_snapshots", [])
    result_state = investigation.invoke(
        {"evidence": evidence_packet, "history": history, "findings": []}
    )
    evidence_packet["investigation"] = result_state["findings"]
    if evidence_packet.get("disk_util", -1.0) >= DISK_CRITICAL_PERCENT:
        return LocalDiagnosticAnalyzer().analyze(evidence_packet)
    selected_provider = provider or _provider_from_environment()
    if not CREWAI_AVAILABLE or selected_provider is None:
        return LocalDiagnosticAnalyzer().analyze(evidence_packet)

    service = credential_service or CredentialService()
    token = _resolve_provider_token(selected_provider, service)
    if token is None:
        return LocalDiagnosticAnalyzer().analyze(evidence_packet)

    try:
        from crewai import LLM, Agent, Crew, Process, Task

        # Construct a text string representing the telemetry snapshot evidence
        cpu_percent = _percent(evidence_packet.get("cpu_util", -1.0))
        ram_percent = _percent(evidence_packet.get("ram_util", -1.0))
        evidence_str = (
            f"Investigation findings: {evidence_packet.get('investigation', [])}\n"
            f"CPU Model: {evidence_packet.get('cpu_model', 'Unknown')}\n"
            f"CPU Total Utilization: {cpu_percent}\n"
            f"RAM Total Utilization: {ram_percent}\n"
            f"System disk used: {_percent(evidence_packet.get('disk_util', -1.0))}\n"
            f"RAM Used: {evidence_packet.get('ram_used_str', 'N/A')}\n"
            f"CPU Temp: {evidence_packet.get('cpu_temp', -1.0)} C\n"
            f"GPU Temp: {evidence_packet.get('gpu_temp', -1.0)} C\n"
            f"Fan Speed: {evidence_packet.get('fan_speed', -1.0)} RPM\n"
            f"Active alerts: {evidence_packet.get('active_incidents', [])}\n"
            f"Top CPU processes: {evidence_packet.get('top_cpu_procs', [])}\n"
            f"Top Memory processes: {evidence_packet.get('top_mem_procs', [])}\n"
        )

        analyst = Agent(
            llm=LLM(
                model=PROVIDER_MODELS[selected_provider], api_key=token, timeout=30
            ),
            role="Senior Systems Performance Analyst",
            goal=(
                "Analyze system telemetry data to diagnose "
                "hardware/software performance issues."
            ),
            backstory=(
                "An expert diagnostic engineer specializing in "
                "identifying resource leaks, thermal throttling, "
                "and process misbehaviors."
            ),
            allow_delegation=False,
            max_iter=3,
            verbose=False,
        )

        local_report = LocalDiagnosticAnalyzer().analyze(evidence_packet)
        heading = "## Recommended Actions"
        findings, actions_text = local_report.rsplit(heading, 1)
        actions = actions_text.strip().splitlines()
        task = Task(
            description=(
                f"Review the sampled evidence:\n{evidence_str}\n"
                f"Prioritize these verified actions:\n{actions_text}\n"
                "Select the first action the user should take. Return only JSON "
                'with the one-based action number, for example {"first_action": 1}.'
            ),
            expected_output="A JSON object containing the integer first_action.",
            agent=analyst,
        )

        crew = Crew(
            agents=[analyst],
            tasks=[task],
            process=Process.sequential,
            verbose=False,
        )

        result = crew.kickoff()
        try:
            selection = json.loads(str(result))
        except (TypeError, ValueError):
            return local_report
        first = selection.get("first_action") if isinstance(selection, dict) else None
        if type(first) is not int or not 1 <= first <= len(actions):
            return local_report
        actions.insert(0, actions.pop(first - 1))
        ranked = [
            f"{i}. {line.partition('. ')[2]}" for i, line in enumerate(actions, 1)
        ]
        findings = findings.replace(
            "**Analysis method**: Local rules",
            "**Analysis method**: Local rules with AI action prioritization",
            1,
        )
        return findings + heading + "\n" + "\n".join(ranked)
    except Exception:
        logger.warning("CrewAI execution failed; falling back to local analysis")

    # Fallback to local rule engine
    analyzer = LocalDiagnosticAnalyzer()
    return analyzer.analyze(evidence_packet)
