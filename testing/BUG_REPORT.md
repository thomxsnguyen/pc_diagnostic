# Observed issues

All findings use the real main window with a synthetic telemetry stream. Severity reflects the effect in the tested scenario. Screenshots are Qt widget captures on macOS.

| ID | Severity and persona | Reproduction | Expected | Actual and evidence |
|---|---|---|---|---|
| U3 | Medium · Troubleshooting user | Supply 62% memory utilization and omit the memory byte count. Open AI Studio, run a diagnosis and compare Evidence snapshot with System Snapshot. | Preserve the known percentage and identify used bytes as unavailable. | Both the evidence and the report show **0.0 B** alongside **62.0%**. The misleading value appears in the diagnostic record. [Report screenshot](screenshots/offline-report.png) |
| U1 | Medium · Gamer | Supply CPU utilization and one CPU temperature, with no per-core readings. Open Sensors. | Identify per-core data as unavailable. | The CPU cores card reports **0 Cores** while the thermal table contains a CPU reading. [Sensors screenshot](screenshots/gamer-sensors.png) |
| U2 | Medium · Unpredictable user | Open the 1280 × 900 main window. Request a 1000 × 700 client area through Qt. | Fit the requested workspace or provide a way to reach controls at the smaller size. | The window retains its 1280 × 900 client area. This reproduces a window constraint. Occlusion on a physical small display was not measured. [Resulting window](screenshots/resize-attempt.png) |
| U4 | Medium · Casual user | Supply CPU and memory percentages without storage capacity or network readings. Open Overview and inspect Storage & network. | Mark missing measurements as unavailable. | Primary Disk displays **Used: 0 GB** and **0%**. Network Bandwidth displays **Active** and zero transfer rates despite the absence of network evidence. [Overview screenshot](screenshots/casual-overview.png) |
| U5 | Low · Developer | Open Processes and type Renderer into the search box with the two-process fixture. | Display a singular count for the one match. | The matching row is correct. The label reads **1 Processes**. [Filtered table](screenshots/developer-filter.png) |

No critical or high-severity failure was observed. The test did not establish hardware-provider reliability, native dialog behavior or long-session stability.
