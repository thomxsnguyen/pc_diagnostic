# Consumer release assessment

## macOS release decision after the thermal fixes

**Apple Silicon beta: proceed. Public macOS production readiness: 7/10; hold.** Both thermal regressions passed. All 211 suite cases passed in 48.89 s, followed by a native Cocoa consumer run of 13 passing cases. The scoped score reflects a functioning beta with an unresolved public-installation gate. Windows was excluded.

The rebuilt DMG passed integrity verification, and the mounted app passed strict ad-hoc signature verification, opened its GUI, and completed an offline diagnosis in its terminal interface. Gatekeeper explicitly rejected the app. This host reported zero valid code-signing identities. Signing with Developer ID, notarization and a standard-user install on a clean Mac remain outstanding. The installer SHA-256 is `b48953015ae1bd55b51f7df555fc315d734ce4e34b3cb1dc1e7cbed597a3c7a7`.

The long temporary-path launch still exited immediately, dark muted card text measured 3.91:1, and the accelerated monitoring benchmark missed the CPU and memory targets in two runs. An independent clean-machine install and live-provider diagnosis were not verified. [Performance results](PERFORMANCE_REPORT.md) · [Desktop retest screenshots](screenshots/thermal-boundary-fixed.png)

## Prior assessment before the thermal fixes

**Thermal fix retest.** QA-09 and QA-10 passed in the desktop UI. Missing thermal coverage shows Unknown. With a valid CPU reading at 80°C the panel and report both flag high temperature. Fixtures at 79.9°C and 80.1°C also passed. The full suite passed 211 tests without expected failures. [Missing sensors](screenshots/missing-thermal-fixed.png) · [80°C retest](screenshots/thermal-boundary-fixed.png)

## Current release decision

**Local macOS beta: proceed. Broad consumer release: hold. Production readiness: 7/10.** The source desktop journeys and rebuilt Apple Silicon disk image passed the four earlier diagnostic regressions. The final suite ran 209 cases in 31.18 seconds: 207 passed and two newly documented thermal cases reproduced failures. Source launches used Cocoa and real hardware; controlled journeys used Qt widgets and synthetic telemetry. The mounted app launched and completed an offline diagnosis through the packaged terminal interface.

| User journey | Current outcome |
|---|---|
| Consumer investigates slowdown | Passed. Process sorting/filtering and offline report identified the busiest process. At 99.9% system disk usage the report said CRITICAL and recommended reviewing storage. |
| Concerned user checks heat | Partial. A 92°C sample produced a heat finding, and −273°C was unavailable. At exactly 80°C the evidence panel and overall report disagreed; missing sensors still yielded a negative thermal-risk verdict. |
| User runs without internet | Passed. A real report exported to a readable PDF with sockets blocked. Simulated timeout, rate-limit and provider errors fell back to local rules. |
| Impatient user switches screens | Passed. Rapid navigation and repeated clicks completed without competing runs; the next diagnostic succeeded. |
| User leaves monitor running | Partial. Sustained CPU and memory alerts fired and recovered in a single session. A 65.41 s native session and 120.008 s accelerated session completed. Overnight usage remains unverified. |
| Temporary CPU spike resolves | Passed. A spike followed by recovery cleared. Replaying one old CPU sample no longer confirmed a sustained alert. |
| Quit during diagnosis and reopen | Passed with a simulated slow worker. Two successive source launches under the same isolated lock directory waited for worker completion and quit. The mounted GUI separately relaunched successfully. Actual remote calls during OS logout were not tested. |

| Category | Score / 10 | Basis |
|---|---:|---|
| Functionality | 8 | Core monitor, diagnosis, filtering and PDF export worked. |
| Reliability | 8 | Source shutdown, repeated diagnoses, stale alerts and packaged restart passed. Long temp-path startup still fails. |
| Diagnostic accuracy | 7 | The four original regressions passed. Two thermal interpretations remain misleading. |
| Performance | 6 | Responsive screen updates and subsecond observed startup; accelerated CPU and RSS budgets missed. |
| UI/UX | 7 | Navigable, readable reports with evidence; thermal feedback and dark muted contrast need work. |
| Error handling | 7 | Offline, mocked API and permission failures degraded gracefully. Silent IPC startup exit and missing thermal context remain. |
| Cross-platform compatibility | Unverified | Native execution on macOS only. |
| Production readiness | 7 | Suitable for a monitored macOS beta. Address thermal consistency and validate release distribution before a broad rollout. |

[Bug reproductions](BUG_REPORT.md) · [UX review](UX_REVIEW.md) · [Performance results](PERFORMANCE_REPORT.md) · [Coverage and rerun commands](TEST_COVERAGE.md)

## Earlier campaign records

**Latest retest.** QA-01 through QA-04 pass as regular regressions. The full suite passed all 207 tests. The rebuilt Apple Silicon DMG passed checksum and ad-hoc signature verification. The mounted app started its GUI and completed a local diagnosis in its terminal interface. AI provider behavior was tested with simulated responses. Earlier findings and results follow as historical evidence.

**Disk-full retest.** QA-01 is fixed in source. At 99.9% system disk usage, the GUI reports CRITICAL, shows Health 50%, and recommends reviewing storage. The full suite passed 202 tests with three known expected failures (QA-02 through QA-04). The original assessment below records the pre-fix behavior. [Retest screenshot](screenshots/consumer-disk-retest.png)

**Hold the consumer release.** The monitor collected real macOS measurements, completed offline diagnoses, and remained interactive during repeated diagnostic requests. Its overall health verdict can nevertheless give a user the opposite of the advice they need. A simulated system disk at 99.9% utilization received **Health 100%**, **HEALTHY**, and a recommendation to continue normal operation. A stalled stream also turned one high CPU observation into a firing CPU alert.

The source GUI ran through its real entry point on macOS 26.5.1 arm64, using both native Cocoa and Qt offscreen. Automated desktop journeys used real widgets, controlled telemetry, and QTest. The installed project virtual environment supplied the locked dependencies. The existing macOS review bundle received a separate startup smoke test. No production source was changed during this assessment.

## User journeys

| Persona and journey | Result | What happened |
|---|---|---|
| Consumer investigates a slow computer | Partial | At 91% CPU the offline diagnosis identified QA Renderer. Searching and sorting Processes worked. A storage bottleneck escaped diagnosis. |
| Concerned user checks overheating | Partial | Sensors displayed a supplied CPU temperature. A separate 92°C diagnosis identified high operating temperature, and simultaneous CPU, memory and thermal issues produced CRITICAL. An invalid temperature reached the report. |
| User has no internet | Passed locally | With socket connections blocked, the user completed a diagnosis and exported a PDF containing the sampled process and utilization. Simulated provider failures also returned local reports. |
| Impatient user switches screens | Passed | Repeated clicks and three cycles through Sensors, Overview, Processes and AI Studio completed without a competing diagnosis. A second diagnosis completed. |
| Long-term user sees multiple issues | Partial | One GUI session progressed from a brief CPU spike through normal, concurrent persistent CPU and memory alerts, and recovery. A separate 120-second accelerated monitoring run exercised thousands of updates. Overnight behavior remains open. |
| Transient spike resolves | Mixed | A fresh normal sample restored NORMAL. When the collector instead stopped after one high sample, the GUI incorrectly confirmed high CPU five seconds later. |
| Close and reopen during analysis | Partial | The source GUI quit during a delayed diagnostic, waited for completion, and exited successfully. Separate launches and lock reacquisition worked. A live provider request during OS logout and restoration of an interrupted report were not exercised. |

## Scores

Scores are engineering judgments for the observed scope. An 8 denotes a working core flow with bounded gaps, a 6 denotes user-visible failures, and a 5 denotes a release gate.

| Category | Score / 10 | Basis |
|---|---:|---|
| Functionality | 8 | Monitoring, navigation, process search, local diagnosis and export worked. Disk-full diagnosis was absent. |
| Reliability | 6 | Shutdown and repeated diagnoses passed. Stale data caused false alert confirmation. |
| Diagnostic accuracy | 5 | CPU, RAM and heat cases worked. Disk, invalid temperatures and an ungrounded model response undermined the final verdict. |
| Performance | 6 | Fast sampled startup and responsive UI; both resource budgets failed under the repository stress benchmark. |
| UI/UX | 7 | Working search, resize and export; unqualified health percentage and low-contrast secondary text. |
| Error handling | 6 | Provider and permission failures degraded gracefully; a local IPC startup failure silently exited. |
| Cross-platform compatibility | Unverified | Only macOS ran natively. |
| Production readiness | 5 | Correct the misleading diagnoses and stale alerts, then validate the shipping artifact on clean target systems. |

[Bug reproductions](BUG_REPORT.md) · [Coverage and rerun instructions](TEST_COVERAGE.md) · [Performance measurements](PERFORMANCE_REPORT.md) · [UX findings](UX_REVIEW.md)
