# Central issue tracker

Status applies to the stated reproduction and environment. U identifiers preserve the original QA references. Q identifiers were reproduced during remediation. Each finding appears once in the register.

| ID | Features | Priority | Original severity | Finding | Status |
|---|---|---|---|---|---|
| Q01 | F01 F07 F11 | P0 | critical | Quit during diagnosis could abort the process | Fixed and verified |
| U3 | F04 F07 F08 F10 | P1 | medium | Unknown memory bytes displayed as 0.0 B | Fixed and verified |
| U4 | F02 | P1 | medium | Missing I/O displayed as measured capacity and active transfers | Fixed and verified |
| U1 | F03 | P1 | medium | No per-core data displayed as 0 Cores | Fixed and verified |
| Q02 | F02 F13 | P1 | medium | Stale samples looked current and were broadcast on repeated timers | Fixed and verified |
| Q03 | F04 F07 F08 | P1 | medium | Empty diagnostic snapshot received a healthy rating | Fixed and verified |
| Q04 | F05 | P1 | high | Thermal table accepted fan RPM as degrees and retained stale current temperatures | Fixed and verified |
| Q05 | F03 F04 F05 | P1 | medium | Missing gauges displayed zero or a previous measurement | Fixed and verified |
| Q06 | F06 | P1 | medium | Top-memory banner could identify a smaller process and retain it after dropout | Fixed and verified |
| Q07 | F09 | P1 | medium | A gap in sensor data counted toward continuous high-load debounce | Fixed and verified |
| Q08 | F07 F08 | P1 | medium | Empty provider responses could appear as completed reports | Fixed and verified |
| Q09 | F10 | P1 | high | PDF export reported success for an invalid destination | Fixed and verified |
| U2 | F14 F02 | P2 | medium | Window could not shrink to 1000 × 700 | Fixed and verified |
| Q10 | F01 F13 | P2 | medium | Opening the dashboard imported the full optional AI SDK | Fixed and verified |
| Q11 | F06 F13 | P2 | medium | Hidden process pages still enumerated processes on the GUI thread | Fixed and verified |
| U5 | F06 F14 | P3 | low | A single search match was labeled 1 Processes | Fixed and verified |
| P01 | F13 | P2 | Medium | CPU and resident memory exceed benchmark budgets | Deferred |

## Feature index

- **F01 Application startup and initialization** — Q01, Q10
- **F02 Dashboard and navigation** — U4, Q02, U2
- **F03 CPU monitoring** — U1, Q05
- **F04 Memory monitoring** — U3, Q03, Q05
- **F05 Thermal monitoring** — Q04, Q05
- **F06 Process monitoring** — Q06, Q11, U5
- **F07 AI diagnostic analysis** — Q01, U3, Q03, Q08
- **F08 Offline diagnostic analysis** — U3, Q03, Q08
- **F09 Alerts and notifications** — Q07
- **F10 PDF report generation** — U3, Q09
- **F11 Settings and configuration** — Q01
- **F12 Cross-platform compatibility** — Windows installer and physical device verification pending; no confirmed platform-specific defect.
- **F13 Performance and resource consumption** — Q02, Q10, Q11, P01
- **F14 UI organization and accessibility** — U2, U5
