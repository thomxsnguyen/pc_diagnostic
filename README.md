# PC Diagnostic

A cross-platform PC telemetry monitor and AI-driven troubleshooting tool that tracks CPU, memory, storage, network, thermals, and fan speeds in real time. It features a thread-safe rolling cache, threshold-based alerts with debounce and hysteresis, and an on-demand CrewAI diagnostic engine that analyzes live telemetry snapshots to deliver actionable remediation recommendations.

---

## Desktop walkthrough

See live CPU and process readings, a controlled high-CPU alert, the local diagnostic report and its exported PDF. Process names and IDs are anonymized in the recording. [Watch the walkthrough](docs/demo/walkthrough.gif).

The macOS installer is currently a local review build. Public download, clean-machine installation and end-to-end Windows validation are pending. [Delivery evidence](docs/delivery/checklist.md).

## Key Features

- **Real-Time Telemetry Dashboard:** Multi-panel Rich terminal UI displaying overall and per-core CPU load, memory utilization, disk I/O, network bandwidth, and ranked process tables.
- **Hardware-Level Sensor Integration:** Native macOS Apple Silicon / Intel SMC thermals & fan speeds (via C helper), and Windows hardware sensors (via LibreHardwareMonitor WMI).
- **Threshold Alerting Engine:** Multi-state (`NORMAL` → `PENDING` → `FIRING`) alert evaluator with configurable debounce duration, hysteresis margins, OS notifications, and incident logging.
- **On-Demand AI Diagnostics:** Trigger full-system diagnostics at the press of a key (`d`), using local rules and recent telemetry. An optional CrewAI agent prioritizes the verified actions. The report remains available offline.
- **Robust Pipeline Architecture:** Strict layered flow (`Providers → Collector → Normalizer → RollingCache → Consumers`) ensuring high fault tolerance and pluggability.

---

## Quickstart

### 1. Prerequisites
- **Python:** `>= 3.11`
- **macOS:** Xcode Command Line Tools (`xcode-select --install`) for native SMC thermal helper compilation.
- **Windows:** [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) (optional, for advanced thermal and fan sensors).

### 2. Installation

Clone the repository and set up a virtual environment:

```bash
git clone https://github.com/thomxsnguyen/pc_diagnostic.git
cd pc_diagnostic

# Using standard venv
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .
```

Or using [`uv`](https://github.com/astral-sh/uv):
```bash
uv sync
```

### 3. Configure AI Diagnostics (Optional)

PC Diagnostic automatically uses a local rule-based engine if no API keys are present. To enable LLM-powered multi-agent diagnostics, create a `.env` file in the project root:

```bash
# Set at least one of the following:
OPENAI_API_KEY="your-openai-api-key"
# or
GEMINI_API_KEY="your-gemini-api-key"
# or
ANTHROPIC_API_KEY="your-anthropic-api-key"
```

---

## Usage

### Default startup mode

If a graphical desktop is available and `PySide6` is installed, the app starts in the desktop GUI by default.

```bash
python -m pc_diagnostic.main
```

### Interactive Terminal Dashboard

Run the Rich terminal dashboard explicitly:

```bash
python -m pc_diagnostic.main --tui
# or with custom refresh rate (e.g. 0.5s):
python -m pc_diagnostic.main --tui --refresh-rate 0.5
```

#### Keyboard Controls
| Key | Action |
| :--- | :--- |
| `q` | Quit the dashboard |
| `d` | Run on-demand AI system diagnosis overlay |
| Any key | Close diagnosis report overlay |

### Desktop GUI Mode

Force the desktop GUI version:

```bash
python -m pc_diagnostic.main --gui
```

### Log / Headless Mode

For automated environments, CI pipelines, or non-TTY terminals:

```bash
python -m pc_diagnostic.main --log
```

---

## CLI Options

```text
usage: main.py [-h] [--gui] [--tui | --cli] [--log | --no-dashboard]
               [--theme {oled_stealth,clean_light}] [--refresh-rate REFRESH_RATE]

A cross-platform PC telemetry monitor and AI-diagnostic tool

options:
  -h, --help            show this help message and exit
  --gui                 Run desktop GUI application (default if display is available)
  --tui, --cli          Run interactive terminal dashboard (Rich TUI)
  --log, --no-dashboard
                        Run in headless stdout log fallback mode
  --theme {oled_stealth,clean_light}
                        GUI color theme (default: oled_stealth)
  --refresh-rate REFRESH_RATE
                        Dashboard refresh rate in seconds (default: 1.0)
```

---

## Development & Testing

Run the test suite using pytest:

```bash
pytest
```

Run linting and type checks:

```bash
ruff check .
mypy src/
```

### Standalone Packaging

Build standalone binary and installers:

```bash
# Build standalone binary via PyInstaller
python build_binaries.py

# Package macOS App Bundle and Drag-and-Drop DMG
python package_mac.py
```

---

## Documentation

Start with the [documentation index](docs/README.md) for setup guides, architecture notes, release checks and project plans.

---

## License

This project is licensed under the MIT License.