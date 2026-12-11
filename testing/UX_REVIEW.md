# Desktop usability and accessibility

**Thermal fix retest.** QA-09 and QA-10 passed in the desktop UI. Missing thermal coverage shows Unknown. With a valid CPU reading at 80°C the panel and report both flag high temperature. Fixtures at 79.9°C and 80.1°C also passed. The full suite passed 211 tests without expected failures. [Missing sensors](screenshots/missing-thermal-fixed.png) · [80°C retest](screenshots/thermal-boundary-fixed.png)

## Current desktop observations

AI Studio now gives storage-specific guidance at 99.9% used. The red 50% health badge, CRITICAL status and storage recommendation agree. The −273°C fixture now displays an unavailable CPU reading in the report. [Disk retest](screenshots/consumer-disk-retest.png) · [Invalid temperature retest](screenshots/consumer-sensor-retest.png)

The thermal panel still disagrees with the report at 80°C. In the same window the user sees a yellow Health 76% badge, a detected throttling risk, a HEALTHY report and no recommended action. Without thermal measurements the panel still makes a negative risk assessment. Resolve these contradictions before optimizing wording or layout. [80°C evidence](screenshots/thermal-boundary.png) · [Absent sensor evidence](screenshots/missing-thermal.png)

All six navigation controls activated via Space after focus was assigned. Tab reached the selected sidebar item; keyboard search/edit, 1000 × 700 resize, PDF output and rapid navigation were exercised. Native minimize and maximize state changes passed. Dark muted text remains #6F7680 against #15171B (3.91:1). Screen readers, native file dialogs and comprehension by real participants remain unverified.

## Earlier campaign records

**The clearest usability problem is false reassurance.** The AI Studio screenshot from the disk-full case shows a green “Health 100%” badge, a HEALTHY heading, and a no-action recommendation. The screen presents three mutually reinforcing signals, although the reported health score never considers storage. Show the scope of the assessment and name any excluded or missing measurements adjacent to the verdict. [Disk-full screenshot](screenshots/consumer-disk.png)

| User task | Observed behavior | Assessment |
|---|---|---|
| Find a busy process | Sort by CPU, search for Renderer, switch away and return. The filtered row and query persisted. | Good continuity for a power user. PID and CPU readings are more actionable alongside a process name. |
| Investigate heat | The fixture displayed a temperature in Sensors; a separate hot-machine report produced a thermal finding and an airflow recommendation. | The explicit temperature and reversible next check are understandable. Show measurement validity before offering a recommendation. [Thermal report](screenshots/consumer-thermal.png) |
| Read a diagnosis | The evidence panel sits beside a scrollable report. Exported PDF preserved evidence. The investigation distinguishes recent readings from the current busiest process. | Consistent layout, but “AI Studio” gives a first-time user little indication that this is where to diagnose a slowdown. Consider “Diagnose” as the sidebar label. |
| Work during diagnosis | The run control disabled, loading state appeared, navigation worked, then export and another run became available. | Clear feedback and duplicate-request protection. |
| Use keyboard | Tab reached the selected sidebar item. Down Arrow moved focus through Overview, Sensors, Processes, Alerts, AI Studio and Settings. Space activated focused navigation. Text search accepted keyboard edits. | Sidebar group is operable. Screen reader announcements, full keyboard-only export, high zoom and native Full Keyboard Access settings remain unverified. |
| Resize and change theme | A 1000 × 700 Qt window retained access to Run diagnosis. Theme-switch tests passed. The actual Cocoa window reported minimized and maximized states on request. | Physical display clipping, system font scaling and color-vision perception need device/user testing. |

Dark-card primary text measured 15.44:1 against its background; muted text measured 3.91:1. Light-card primary and muted text measured 17.85:1 and 4.76:1 respectively. These are computed token-pair ratios. Selected badges, overlays, plots and text antialiasing need separate checks. Contrast and wording are engineering observations; no human participants were recruited.

The six `consumer-*.png` files are captures from this run. Screenshot timestamps, health and sample counts belong to synthetic fixtures. Older screenshots in the directory document earlier runs.
