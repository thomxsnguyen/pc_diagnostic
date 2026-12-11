# Executed coverage

## macOS-only release retest

211 passed, zero expected failures. The 13 consumer tests separately passed using native Cocoa with `QT_QPA_PLATFORM=cocoa uv run python -m pytest testing/test_consumer_diagnosis.py -q`. The Python module invocation makes the repository's test helpers importable when running that file alone; an earlier standalone pytest launcher invocation failed to import the helpers. Real collectors returned 133 psutil readings and 45 SMC readings. RAM and disk capacities matched OS values. The mounted GUI and offline packaged diagnosis passed; Gatekeeper rejected the ad-hoc distribution. No Windows work was performed.

**Thermal fix retest.** QA-09 and QA-10 passed in the desktop UI. Missing thermal coverage shows Unknown. With a valid CPU reading at 80°C the panel and report both flag high temperature. Fixtures at 79.9°C and 80.1°C also passed. The full suite passed 211 tests without expected failures. [Missing sensors](screenshots/missing-thermal-fixed.png) · [80°C retest](screenshots/thermal-boundary-fixed.png)

## Current execution

The existing 207 cases passed. Two additional real-window thermal cases were added, giving 209 collected cases in the final run, 207 passed and two strict expected failures. A separate unmasked run produced two assertion failures confirming the expected symptoms. No production code was changed.

```sh
QT_QPA_PLATFORM=offscreen uv run pytest tests testing -q -ra
QT_QPA_PLATFORM=offscreen PCQA_REPORT_CAPTURE=1 uv run pytest testing/test_consumer_diagnosis.py -q -ra
QT_QPA_PLATFORM=offscreen uv run pytest --runxfail testing/test_consumer_diagnosis.py -k agrees -q
```

| Coverage | Result in this run |
|---|---|
| Native hardware | macOS 26.5.1 arm64. psutil produced 133 readings, SMC 45. RAM capacity 25,769,803,776 B and root capacity 994,610,155,520 B matched OS measurements. CPU 90.7% versus 92.9% in a later psutil interval is consistent with sampling differences, not independent calibration. CPU/GPU temperatures were 66.35°C and 36.51°C. Battery and storage temperature metrics were present. Battery charge/runtime, independent thermal calibration and discrete GPU load remain unverified. |
| Graceful degradation | Injected disk permission denial removed disk usage and preserved CPU. Missing SMC helper, WMI timeout/error, invalid temperature, absent readings, offline sockets and mock provider rejection, 429, timeout and reconnection were exercised. |
| Diagnostics, alerting and history | Normal, CPU, memory, disk-full, thermal and combined fixtures ran; cache ordering, bounded eviction, concurrent access, stale-sample suppression, transient recovery, sustained alerts and hysteresis passed. AI selection and invented-response rejection used simulated providers. The two thermal-label disagreement cases failed. |
| Packaging and platforms | Verified DMG checksum and mounted app signature. Fresh isolated app settings, offscreen GUI launch, duplicate launch, restart and frozen terminal diagnosis were exercised. Linux and unknown-platform registry selection yielded psutil; Windows yielded psutil + LHM (simulated). Native Windows/Linux, clean-machine installation and notarization were not verified. |
| Shutdown, concurrency and accessibility | Repeated shutdown-during-analysis test twice with the same isolated lock directory; both workers finished and both processes exited. Real-widget navigation, process search, repeated diagnostic clicks, report export and loading states passed. Overnight background usage, live-provider latency/quality and assistive-device behavior remain unverified. |

## Earlier campaign records

**Latest retest.** QA-01 through QA-04 pass as regular regressions. The full suite passed all 207 tests. The rebuilt Apple Silicon DMG passed checksum and ad-hoc signature verification. The mounted app started its GUI and completed a local diagnosis in its terminal interface. AI provider behavior was tested with simulated responses. Earlier findings and results follow as historical evidence.

**Disk-full retest.** QA-01 is fixed in source. At 99.9% system disk usage, the GUI reports CRITICAL, shows Health 50%, and recommends reviewing storage. The full suite passed 202 tests with three known expected failures (QA-02 through QA-04). The original assessment below records the pre-fix behavior. [Retest screenshot](screenshots/consumer-disk-retest.png)

**193 passed, four strict expected failures, 30.89 seconds** across 197 collected cases in the final run. Expected failures reproduce QA-01 through QA-04 and are release findings. An unexpected pass will flag a changed result. Python 3.13.15, pytest 9.1.1, macOS arm64. PySide6, pytest-qt and QTest drove real widgets. No provider credentials or paid calls were needed.

From the repository root, run the following in sequence. Keep other source GUI launches closed while the shutdown subprocess owns the normal single-instance key.

```sh
uv sync --locked --group dev
QT_QPA_PLATFORM=offscreen uv run pytest tests testing -q -ra
QT_QPA_PLATFORM=offscreen PCQA_REPORT_CAPTURE=1 uv run pytest testing/test_consumer_diagnosis.py -q -ra
QT_QPA_PLATFORM=offscreen uv run python tests/gui_performance_check.py --duration 120
```

| Area | Passed / exercised | Failed, blocked or untested |
|---|---|---|
| Startup / navigation | Native and offscreen source launches; real main window, all six screens, keyboard navigation, minimize/maximize, resize, empty-cache fixture, repeated lock acquisition, active-worker shutdown. Existing bundle stayed up for five seconds and a second bundle activation exited 0. | Long temporary IPC path silently exited. Bundle smoke used offscreen Qt and was terminated by the harness. Clean OS installation, signing and fresh current-source bundle untested. |
| Hardware | Actual psutil and SMC returned 133 and 45 readings in one sample. RAM capacity 25,769,803,776 bytes matched sysctl. Root capacity 994,610,155,520 bytes matched OS disk usage. CPU 100% agreed with a separate later psutil interval on this busy host; same backend so not independent calibration. SMC returned CPU 70.43°C, GPU 34.01°C, battery and storage temperature metrics. | No calibrated external temperature reference; battery charge/runtime, discrete GPU load, other hardware models unverified. Disk permission denial simulated by raising PermissionError: CPU survived, disk usage was absent. |
| Diagnostic rules | GUI cases exercised normal, high RAM, high temperature and concurrent CPU/RAM/heat. High CPU plus named process was verified in an exported PDF. Branch tests checked CPU only, thermal only, both and neither. Debounce, hysteresis and interruption by a missing value ran. | Disk 99.9% omitted and invalid thermal data printed. Accuracy of a real model unverified. |
| AI and errors | Offline with blocked sockets, no credentials, fake rejected request, connection reset, simulated rate-limit error, timeout exception and empty model result. Worker runs off UI thread. Fake credential storage/settings flows ran. | Times out via injected exception; no live network timeout or rate-limit latency measured. Invented GPU reading accepted. Local action wording inspected; comprehensive live model safety and hallucination rate unverified. |
| History / alerts | Rolling eviction, concurrent cache access, ordering under normal collection, duplicate publication suppression, stale badge, short recovered spike, sustained concurrent CPU/RAM alerts and recovery. | Stale snapshot confirmed CPU debounce. Wall-clock reversal and persisted cross-session history untested. |
| Stability | Accelerated GUI benchmark, native live-telemetry sampling, repeated diagnoses and graceful worker shutdown. Hidden process page scan suppression tested. | No overnight leak test, per-subprocess leak instrumentation or real provider request-count audit. |
| Platform | Actual macOS source and pre-existing bundle. Mock sys.platform produced psutil + LHM on Windows and psutil alone on Linux/unknown. SMC compile, execution and timeout failures and WMI query errors exercised by existing tests. | Windows/Linux desktop runs, Windows installer, missing OS permissions prompts, and unsupported-machine field behavior unverified. |
| Accessibility | Real keyboard actions, both theme token sets, report layout capture and 1000 × 700 rendering. | Screen readers, user comprehension study, native file picker and touch interaction untested. |

An initial overlapping launch occupied the app lock, invalidating one shutdown check. It passed alone and in the final full suite. A separate run under a long temporary directory failed two single-instance tests. Real entry-point reproduction under an even longer directory also exited immediately; see QA-05. The final run used the normal temporary directory.

New regression cases are in [test_consumer_diagnosis.py](test_consumer_diagnosis.py). Provider failure scenarios extend [test_desktop.py](test_desktop.py). Test-only credential fixtures now support opening Settings.
