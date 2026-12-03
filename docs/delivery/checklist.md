# PC Diagnostic Monitor — Project Delivery Checklist

## Objective

Deliver a reliable, installable desktop diagnostic application, validate its functionality on supported platforms, and collect real-world user feedback.

**Progress:** 2 of 7 milestones complete. The demonstration and source-level workload validation are documented below. Platform release acceptance remains open.

## Delivery checklist

- [ ] **Publish a GitHub release**
  - Provide a downloadable macOS DMG.
  - Include installation instructions, release notes, and known limitations.

- [ ] **Test installation on a clean Mac**
  - Verify that the application runs without Python or development dependencies.
  - Test application launch, sensor collection, diagnostics, and PDF export.
  - Record the macOS version and hardware tested.

- [ ] **Verify Windows compatibility**
  - Run the entire application on an actual Windows machine.
  - Verify monitoring, alerting, diagnostics, and optional sensor integration.
  - Document unsupported features and hardware limitations.

- [x] **Create a short product demonstration**
  - Show live system monitoring and process activity.
  - Demonstrate alerting, diagnostic report generation, and PDF export.
  - Add the demonstration link to the project README.

- [ ] **Recruit 5–10 external testers**
  - Ask friends or classmates to install and use the application.
  - Collect feedback on installation, usability, and diagnostic usefulness.
  - Record operating systems tested and actual tester counts.

- [x] **Validate diagnostic recommendations**
  - Create controlled CPU, memory, and process workloads.
  - Compare diagnostic reports against the known workload conditions.
  - Record correct observations, missed issues, and misleading recommendations.
  - Distinguish suspected causes from verified causes.

- [ ] **Address feedback from testers**
  - Document bugs, feature requests, and usability issues.
  - Prioritize and resolve actionable feedback.
  - Retest fixes and document subsequent improvements.

## Delivery evidence

| Metric | Result |
| --- | --- |
| Published release URL | Pending |
| Clean macOS installation | Pending |
| End-to-end Windows test | Pending |
| Product demo | [Desktop walkthrough](../demo/walkthrough.gif), linked from the README. Eight frames include anonymized live monitoring, a controlled CPU alert, local analysis and a rendered PDF export. |
| External testers | Pending |
| Diagnostic scenarios evaluated | Bounded CPU and memory workloads, process ranking and a controlled sustained CPU incident. See the validation log. |
| Feedback-driven improvements | Pending |

## Tester feedback log

| Date | OS / hardware | Issue or feedback | Action taken | Status |
| --- | --- | --- | --- | --- |
| | | | | |

## Diagnostic validation log

| Scenario | Expected observation | Actual report | Result | Follow-up |
| --- | --- | --- | --- | --- |
| One busy CPU worker on a multicore host | Worker ranks highly even when host load is below the high-CPU threshold. | Independent process sample 92.4% CPU, app ranked its PID first. Host CPU was 69%; local report issued a memory warning at 86.1% RAM. | Expected | Worker disappeared from the CPU list after exit. |
| Separate 256 MiB allocation | Process appears in memory leaders if large enough, report reflects overall memory use. | Worker RSS 273 MiB and appeared in the memory leaders. System RAM was 91.02% while holding the allocation and 89.97% after exit. | Expected | Baseline was already 91.02%. A snapshot alone cannot attribute pressure to this worker. |
| Controlled sustained CPU incident | Sustained 96% CPU fires the CPU rule and generates a report. | GUI displayed the firing incident, generated the local report and exported a readable PDF. | Passed in source GUI | Regression test checks that CPU and its confirming alert count as one condition. |

## Definition of done

All seven checklist items are completed, supporting evidence is recorded, and the README accurately describes verified compatibility, installation instructions, and known limitations. Only measured and verified outcomes should be used in resume claims.

## Release readiness review — December 2, 2026

**Hold the public macOS download pending Gatekeeper and clean-install verification.** The seven milestones above track product delivery. Use the checks below when preparing the installer attached to a release.

| Check performed | Result | Scope |
| --- | --- | --- |
| Automated tests | 147 passed with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q` | Apple Silicon development Mac, source checkout at `bedab05` |
| Disk image integrity | `hdiutil verify dist/PC-Diagnostic-Installer.dmg` passed | Existing local image. Its checksum covers image integrity only. |
| App signature and launch policy | `codesign -dv` reported an ad hoc signature and no team identifier. `spctl --assess --type execute -vv` rejected the app. | Local app under `dist`. Repeat on the installed copy from the final downloaded image. |
| Repository hygiene at initial review | Git tracked `pc_diagnostic.log` and `pc_diagnostic_alerts.log`. | Logs may contain machine-specific details. Secret exposure has not been established. |

### Before distributing a build

- [ ] **Verify download-to-launch on macOS.** Sign the final app and its bundled helper with the release identity, notarize the distribution and staple the ticket. Download the resulting DMG in a browser on a clean Mac, drag the app into Applications and launch it as a standard user with normal Gatekeeper settings. Record the OS, architecture, signing identity, assessment result and whether sensors work without developer tools.
- [ ] **Inspect the exact release files.** Review tracked logs and release contents for credentials, usernames, paths, process details, developer files and local configuration. Remove private material from the distribution and keep future runtime logs out of version control. If a credential is found, revoke it and assess repository history. Record findings without copying secret values into tickets.
- [ ] **Verify the build inputs.** Build from a recorded commit and lockfile, check bundled dependencies for known vulnerabilities and review applicable redistribution notices. Record the OS, architecture, tool versions and SHA-256 digest of each final installer in the release notes.
- [ ] **Verify Windows separately before advertising support.** On a clean standard-user Windows account, run the distributed installer, inspect its publisher and SmartScreen behavior, then launch, export a report and uninstall. Repeat sensor checks with LibreHardwareMonitor absent and present. Record any elevation prompts and which features require them.

### Credentials, privacy and diagnostic output

- [ ] **Verify what leaves the machine.** Use synthetic process names and a test transport to capture a diagnostic request. Compare fields and destination with the selected provider and the disclosure shown before submission. The prompt includes CPU model and utilization, RAM usage, available temperatures and fan speed, active incidents, and top CPU and memory process records. Check startup, local analysis and connection testing separately for unexpected network traffic.
- [ ] **Exercise the credential lifecycle.** With a disposable test credential, save, replace, test and delete the token in the packaged app. Repeat with the vault unavailable and an environment credential present. Verify the selected credential source, sanitized errors and absence of tokens in logs, exports and settings. Check that the active keyring backend is the intended OS vault.
- [x] **Check subprocess credential inheritance in source.** The diagnostic runner now passes the credential directly to the model client. A dummy-token regression test launches a real child through the macOS sensor provider during diagnosis. Repeat on packaged builds. See [runtime privacy checks](runtime_privacy.md).
- [ ] **Treat process names and report text as untrusted input.** Use harmless names containing markup and instruction-like text. Verify that the report treats the names as observations, that viewing or exporting it causes no unexpected file or network access, and that recommendations require a user decision. Inspect a sample PDF and demo recording for identifying details before sharing either.

### Diagnostic acceptance checks

For platform acceptance, run each scenario against the packaged app. Record the build digest, machine, time window, local or cloud mode, independent observation and actual report in the diagnostic validation log above. Use bounded workloads that can be stopped immediately.

| Scenario | Passing observation |
| --- | --- |
| Idle baseline and missing sensors | CPU and RAM roughly agree with the OS monitor over the same interval. Missing sensors are visibly unavailable. The report avoids claiming normal temperatures without readings. |
| Short CPU spike, sustained CPU load and recovery | A sampled spike shorter than five seconds produces no CPU incident. Sustained CPU above 90% fires one incident. It stays active near 90% and clears below 80%. Verify transitions against the alert log. |
| Known memory consumer | A bounded allocation raises the named process in the memory ranking. If total memory stays below the rule threshold, no high-memory incident is expected. Release the allocation and observe recovery. |
| Slow or unavailable provider | With a delayed or failed provider, the UI remains interactive. Inspect the displayed reading age while collection is delayed and verify recovery without restarting. |
| Cloud failure during diagnosis | With a simulated timeout or rejected credential, monitoring continues, local findings remain accessible and the UI identifies which analysis produced the report. |

Keep failed checks open with the affected build and a reproducible observation. Attach only redacted evidence. An unanswered hardware or platform check should appear as a limitation in the release notes.

### December 2 follow-up on the development Mac

- macOS 26.5.1, Apple M5, Python 3.13.15 and PyInstaller 6.21.0. The review build uses the working tree based on commit `bedab05`. Its lockfile SHA-256 is `192b14582e407a25d9bd1e55facd1ccae7b25636e1b912714237afd8891972e8`.
- The first mounted candidate failed deep signature verification in QtCore.framework. DMG staging now preserves framework symlinks and verifies the staged bundle before image creation. Signing failures stop the build.
- The initial Python environment audit reported 121 known advisories across 15 packages. After refreshing the lockfile, upgrading CrewAI and installing the supported provider SDKs, pip-audit reported zero known advisories for the 152 indexed Python distributions checked. It skipped the local application. Native libraries and license notices require separate review.
- All three provider clients constructed successfully using a dummy key without an inference request. Live provider authentication, network-traffic capture and packaged vault operations remain open. The GUI now discloses which fields a configured cloud diagnosis sends.
- The source tests cover restricted sensor access, subprocess credential inheritance, firing thresholds, PDF export, duplicate incident severity and installer symlinks. The controlled workload results above used the source app. Repeat those interactions on the final installed build.
- This Mac has zero valid code-signing identities and the GitHub CLI has no authenticated session. A signed, notarized download and independent Mac and Windows installation records are still pending.

### External tester handoff

Once a platform has a distributable installer, give each tester the release URL, version and checksum. Ask them to install as a standard user, open Overview and Processes, run a local diagnosis, export a PDF, then quit and relaunch. Ask for OS version, hardware family, any installation prompts, and one recommendation they found useful or misleading. Record redacted observations in the tester feedback log. No private process list, API key or complete report is needed.

### Local review installer

The Apple Silicon review image is `dist/PC-Diagnostic-arm64-review.dmg`. SHA-256: `af61ede68291d10623c708c4a1f9d2fdd857c3dfe1463fcf5f8c30c728cb6b1d`. Use the digest to distinguish this build from older local images. For public distribution, sign and notarize a fresh release build, then publish its own checksum.

The updated source suite passed 154 tests. A frozen launch test caught a missing CrewAI model catalog after the dependency update. The packaging spec now includes the provider JSON data, and the macOS build script runs the frozen entry point with `--help`. The rebuilt executable loaded, collected CPU samples and shut down on interrupt. Its bundled helper returned 45 temperature readings on the test Mac. The installer passed disk-image integrity and deep bundle-signature verification. The image is ad hoc signed.

Mounted read-only with a temporary home and a system-only PATH, the installer payload produced CPU snapshots, registered the SMC provider and exited cleanly on interrupt. A separate offscreen GUI launch started the collector and remained running through the 12-second observation. Gatekeeper rejected the ad hoc app. A clean Mac browser-download test is still required.
