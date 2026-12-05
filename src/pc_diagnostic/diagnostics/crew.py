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
        max_t = max(cpu_temp, gpu_temp)
        if max_t > 80.0:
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
        if condition_count >= 2:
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
            f"| Processor | {evidence.get('cpu_model', 'Unknown')} |",
            f"| CPU utilization | {_percent(cpu_util)} |",
            f"| Memory utilization | {_percent(ram_util)} |",
            f"| Memory used | {evidence.get('ram_used_str', 'N/A')} |",
        ]

        if cpu_temp != -1.0:
            report_lines.append(f"| CPU temperature | {cpu_temp:.1f} °C |")
        if gpu_temp != -1.0:
            report_lines.append(f"| GPU temperature | {gpu_temp:.1f} °C |")
        if evidence.get("fan_speed", -1.0) != -1.0:
            report_lines.append(f"| Fan speed | {evidence.get('fan_speed'):.0f} RPM |")

        report_lines.extend(
            [
                "",
                "## Findings & Risk Assessment",
            ]
        )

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
            f"CPU Model: {evidence_packet.get('cpu_model', 'Unknown')}\n"
            f"CPU Total Utilization: {cpu_percent}\n"
            f"RAM Total Utilization: {ram_percent}\n"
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

        task = Task(
            description=(
                "Review this system telemetry evidence packet:\n\n"
                f"{evidence_str}\n\n"
                "Identify any performance anomalies, bottlenecks, "
                "runaway processes, or overheating risks. "
                "Produce a concise professional report using exactly these "
                "markdown sections: '# PC Diagnostic Report', an overall "
                "status and assessment time blockquote, '## Executive "
                "Summary', '## System Snapshot' with a Metric/Current "
                "Reading table, '## Findings & Risk Assessment', and "
                "'## Recommended Actions'. Number findings and actions, "
                "prioritize the highest-impact item first, and do not invent "
                "telemetry that is absent from the evidence. "
                "Label interpretations as hypotheses. "
                "Recommend reversible checks. Avoid destructive commands, "
                "disabling protection, "
                "firmware changes, and opening powered equipment."
            ),
            expected_output=(
                "A concise, decision-ready markdown diagnostic report that "
                "follows the required section order and contains no preamble."
            ),
            agent=analyst,
        )

        crew = Crew(
            agents=[analyst],
            tasks=[task],
            process=Process.sequential,
            verbose=False,
        )

        result = crew.kickoff()
        # crew.kickoff() can return a CrewOutput object; convert to string
        report = str(result).strip() if result is not None else ""
        if report:
            return report
        logger.warning("Provider returned an empty diagnostic report")
        return LocalDiagnosticAnalyzer().analyze(evidence_packet)
    except Exception:
        logger.warning("CrewAI execution failed; falling back to local analysis")

    # Fallback to local rule engine
    analyzer = LocalDiagnosticAnalyzer()
    return analyzer.analyze(evidence_packet)
