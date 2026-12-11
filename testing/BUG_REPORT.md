# Release findings

**Thermal fix retest.** QA-09 and QA-10 passed in the desktop UI. Missing thermal coverage shows Unknown. With a valid CPU reading at 80°C the panel and report both flag high temperature. Fixtures at 79.9°C and 80.1°C also passed. The full suite passed 211 tests without expected failures. [Missing sensors](screenshots/missing-thermal-fixed.png) · [80°C retest](screenshots/thermal-boundary-fixed.png)

## Current consumer retest

QA-01 through QA-04 passed. QA-05 reproduced with a long temporary directory, QA-06 still applies to the same dark theme colors, and QA-08 is measured in the performance report. QA-07 did not reproduce in two launches of the rebuilt mounted app. Its stderr contained Qt font/offscreen plugin warnings and no progress-bar stylesheet parse errors. No visual defect is claimed for those warnings.

| ID · area · severity | Reproduction | Expected and observed | Cause and recommended fix | Evidence and regression |
|---|---|---|---|---|
| QA-09 · thermal evidence · Medium | With CPU 25%, memory 40% and no CPU/GPU thermal readings, open AI Studio and run diagnosis offline. | The report correctly lists both temperatures as unavailable. The adjacent evidence panel labels thermal throttling risk “Not detected.” A user checking for overheating needs “Unknown” when there is no sensor evidence. | Missing readings become −1, the threshold check returns false, and a two-state label renders the negative conclusion. Represent missing coverage explicitly and render it in the panel. See `src/pc_diagnostic/gui/views/diagnostics_view.py:181` and line 685. | [Missing-sensor screenshot](screenshots/missing-thermal.png). Exercise absence of both sensors and partial availability separately. |
| QA-10 · diagnostic consistency · Medium | With CPU 25%, memory 40%, supply exactly 80°C for the CPU. Click Run diagnosis. | The evidence panel says risk “Detected.” The report says HEALTHY and recommends no action. Both use the same captured sample. | The panel uses ≥80°C at `src/pc_diagnostic/gui/views/diagnostics_view.py:181`; the local report uses >80°C at `src/pc_diagnostic/diagnostics/crew.py:96`. Share a threshold predicate and describe high temperature as an observation; actual throttling needs separate evidence. | [Boundary screenshot](screenshots/thermal-boundary.png). Check agreement just below, at and above the boundary. |

Both new cases are strict expected failures in [the consumer GUI tests](test_consumer_diagnosis.py). Running with `--runxfail` reproduced the two specific assertion failures.

## Earlier campaign records

**Latest retest.** QA-01 through QA-04 pass as regular regressions. The full suite passed all 207 tests. The rebuilt Apple Silicon DMG passed checksum and ad-hoc signature verification. The mounted app started its GUI and completed a local diagnosis in its terminal interface. AI provider behavior was tested with simulated responses. Earlier findings and results follow as historical evidence.

**Disk-full retest.** QA-01 is fixed in source. At 99.9% system disk usage, the GUI reports CRITICAL, shows Health 50%, and recommends reviewing storage. The full suite passed 202 tests with three known expected failures (QA-02 through QA-04). The original assessment below records the pre-fix behavior. [Retest screenshot](screenshots/consumer-disk-retest.png)

Severity reflects user impact in the observed case. QA-01 through QA-04 have strict expected-failure tests in `testing/test_consumer_diagnosis.py`.

| ID · area · severity | Reproduction and evidence | Expected → observed | Likely cause / source | Fix and regression |
|---|---|---|---|---|
| QA-01 · diagnostics · High | Publish 35% CPU, 42% RAM, 55°C and root disk 99.9% used. Click Run diagnosis. [Screenshot](screenshots/consumer-disk.png) | Flag critically low free space or qualify coverage → HEALTHY, Health 100%, no action required. | Disk usage is collected but omitted from the evidence packet at `src/pc_diagnostic/gui/views/diagnostics_view.py:164` and health calculation at line 520. | Include system-volume free bytes, total and utilization. Test low capacity, missing capacity and recovery. |
| QA-03 · alerts/history · High | Publish one 95% CPU sample, tick the GUI bridge, stop publishing, and tick 5.1 seconds later. See stale-sample regression. | Report stale telemetry only → CPU also transitions to FIRING. A disconnected collector can look like a sustained incident. | `src/pc_diagnostic/gui/bridge.py:220` evaluates the last snapshot on timer ticks using current wall time. | Advance metric debounce on fresh observations. Keep a separate clock for staleness. Test the freeze and recovery. |
| QA-04 · AI report integrity · High | Supply no GPU temperature. A simulated successful provider returns a confirmed 113°C GPU reading. | Reject or flag the unsupported numeric claim → report returned verbatim. This demonstrates acceptance, not a measured live-model hallucination rate. | `src/pc_diagnostic/diagnostics/crew.py:348` accepts a nonempty string. | Render confirmed readings from telemetry and validate model evidence references. Retain the fabricated-reading test. |
| QA-02 · sensor validation · Medium | Supply −273°C as the CPU sensor value through the GUI fixture and run diagnosis. [Screenshot](screenshots/consumer-sensor.png) | Show an invalid/unavailable reading → impossible operating temperature appears in the report. | `src/pc_diagnostic/normalizer.py:34` checks finiteness; `src/pc_diagnostic/diagnostics/crew.py:170` excludes only the missing-value sentinel. | Apply sensor-specific plausibility checks. Test invalid, unavailable, zero and valid readings through collection and reporting. |
| QA-05 · startup · Medium | Start source GUI alone with TMPDIR nested beneath a 90-character directory name. Process exits 0 before opening the window. Two guard tests also failed with long temporary socket paths. | Open, or explain IPC setup failure → silent successful exit. | `src/pc_diagnostic/gui/single_instance.py:44` returns the same false result for listen failure as for a duplicate. `src/pc_diagnostic/gui/app.py:261` treats it as an existing instance. Socket path length is the likely trigger. | Distinguish lock contention and listen errors. Exercise a long temp path and a real duplicate separately. |
| QA-06 · accessibility · Low | Compare OLED muted text #6F7680 against card #15171B. See UX review. | Readable small secondary text → calculated contrast 3.91:1, below the 4.5:1 review target. | `src/pc_diagnostic/gui/theme.py:53` defines the color. | Lighten muted text; test token pairs on each surface and verify rendered labels. |
| QA-07 · packaged UI · Low | Start existing macOS app bundle with Qt offscreen. Stderr repeatedly prints “Could not parse stylesheet of object QProgressBar”. | Progress bars render without parser errors → package emits style errors. Exact visual effect unverified. | Current styling candidate is `src/pc_diagnostic/gui/components/per_core_grid.py:75`; exact bundled source revision unknown. | Verify current source against a fresh package. Capture Qt warnings and inspect bars in native rendering. |
| QA-08 · performance · Medium | Run the supplied GUI benchmark for 120 seconds. [Measurements](PERFORMANCE_REPORT.md) | Meet the benchmark’s CPU and memory budgets → both fail while frame throughput passes. | Measurement at `tests/gui_performance_check.py:98`; allocation and CPU hot spots unisolated. | Profile paint and data delivery separately, measure idle baseline, repeat on target hardware. |

## Earlier test campaign

The following observations predate this run. The current suite exercises their repairs, including missing readings, singular process counts and the smaller window.

### Original observations

All findings use the real main window with a synthetic telemetry stream. Severity reflects the effect in the tested scenario. Screenshots are Qt widget captures on macOS.

| ID | Severity and persona | Reproduction | Expected | Actual and evidence |
|---|---|---|---|---|
| U3 | Medium · Troubleshooting user | Supply 62% memory utilization and omit the memory byte count. Open AI Studio, run a diagnosis and compare Evidence snapshot with System Snapshot. | Preserve the known percentage and identify used bytes as unavailable. | Both the evidence and the report show **0.0 B** alongside **62.0%**. The misleading value appears in the diagnostic record. [Report screenshot](screenshots/offline-report.png) |
| U1 | Medium · Gamer | Supply CPU utilization and one CPU temperature, with no per-core readings. Open Sensors. | Identify per-core data as unavailable. | The CPU cores card reports **0 Cores** while the thermal table contains a CPU reading. [Sensors screenshot](screenshots/gamer-sensors.png) |
| U2 | Medium · Unpredictable user | Open the 1280 × 900 main window. Request a 1000 × 700 client area through Qt. | Fit the requested workspace or provide a way to reach controls at the smaller size. | The window retains its 1280 × 900 client area. This reproduces a window constraint. Occlusion on a physical small display was not measured. [Resulting window](screenshots/resize-attempt.png) |
| U4 | Medium · Casual user | Supply CPU and memory percentages without storage capacity or network readings. Open Overview and inspect Storage & network. | Mark missing measurements as unavailable. | Primary Disk displays **Used: 0 GB** and **0%**. Network Bandwidth displays **Active** and zero transfer rates despite the absence of network evidence. [Overview screenshot](screenshots/casual-overview.png) |
| U5 | Low · Developer | Open Processes and type Renderer into the search box with the two-process fixture. | Display a singular count for the one match. | The matching row is correct. The label reads **1 Processes**. [Filtered table](screenshots/developer-filter.png) |

No critical or high-severity failure was observed. The test did not establish hardware-provider reliability, native dialog behavior or long-session stability.
