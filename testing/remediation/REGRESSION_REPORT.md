# Regression and persona replay

**181 tests passed in 18.37 seconds.** The final run included the repository unit and integration tests, GUI component tests, and the desktop persona suite. Ruff passed on src, tests and testing. Strict mypy passed on all 41 production source files.

## Comparison

The original persona suite had seven passes and three expected failures. Running the full original suites with expected-failure handling disabled yielded 161 passes and three failures. Adding two checks for the originally documented I/O and count-label findings produced five failures and seven passes in the reproduction-only persona run. All original expected-failure markers were removed following behavioral verification.

| Original persona goal set | Before | After | Primary interactions before / after |
|---|---:|---:|---:|
| Casual | 2/2 | 2/2 | 1 / 1 |
| Gamer | 2/3 | 2/3 | 1 / 1 |
| Developer | 2/2 | 2/2 | 9 / 9 |
| Troubleshooting | 3/3 | 3/3 | 5 / 5 |
| Unpredictable | 2/3 | 3/3 | 17 / 17 |
| **Total** | **11/13 (84.6%)** | **12/13 (92.3%)** | **33 / 33** |

The gamer can now correctly identify missing per-core data. The original goal asked for the actual core count and the synthetic fixture supplies none, so it remains incomplete. Interaction counts cover the original primary paths under the prior report's convention. The resize regression additionally clicked AI Studio to verify navigation after shrinking; that verification click is excluded from both primary-path counts.

| Original reported issues still reproducing | Critical | High | Medium | Low |
|---|---:|---:|---:|---:|
| Before | 0 | 0 | 4 | 1 |
| After | 0 | 0 | 0 | 0 |

During remediation, additional controlled probes discovered a quit-time crash, PDF false-success reporting, an RPM-as-temperature error, incomplete-data and stale-data faults, and redundant process work. These appear separately in the [central register](ISSUE_TRACKER.md). They were outside the original five-finding denominator.

## Coverage and reproduction

```sh
QT_QPA_PLATFORM=offscreen PCQA_CAPTURE=1 .venv/bin/python -m pytest -q tests testing
.venv/bin/ruff check src tests testing
.venv/bin/mypy src
```

- All five personas exercised the actual main window with synthetic snapshots, using Qt mouse and keyboard events. Diagnostic export used the Qt save dialog and Qt PDF text extraction. Original snapshots were preserved in the before directory. Only after images are refreshed by this command.
- Provider cases include a rejected request, a connection reset, a blank reply, and a timeout followed by a successful provider response in the same window. PDF failure was reproduced against a nonexistent destination directory. The core monitoring and local analysis path ran without provider credentials. No external models or hardware stress were used for verification.
- The shutdown regression starts the real GUI event loop in a subprocess. Before the fix it returned while the worker was still running and emitted the QThread destruction diagnostic. Afterward the worker completed and the subprocess exited normally. Existing tests also exercise single-instance behavior, collector stop, debounce, hysteresis, dispatcher cooldown, credential failure handling, and concurrent cache access.
- A fresh PyAutoGUI native attempt launched the synthetic Cocoa window and checked window ownership at the intended Sensors click point. Another window owned that point, so no global click was sent. All saved evidence comes from the application widget. Native dragging, macOS save panels, Windows notifications and human accessibility behavior remain unverified.
