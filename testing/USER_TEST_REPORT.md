# PC Diagnostic desktop user test · December 4, 2026

**The synthetic high-CPU case could be traced from Overview to a named process and exported as a readable PDF. Missing measurements were the largest source of misleading information.** Both provider-error simulations recovered to a local report. See the [issue register](BUG_REPORT.md) and [prioritized recommendations](USABILITY_REPORT.md).

## Environment and scope

The documented native entry point is `.venv/bin/python -m pc_diagnostic.main --gui`. The existing macOS Python 3.13 environment supplied PySide6 and pytest-qt. PyAutoGUI was installed into that environment. macOS accessibility and screen-capture preflights passed. PyAutoGUI captured a 3600 × 2338 image on a 1800 × 1169 logical desktop, but attempts to capture the test window included unrelated windows. Those images were discarded. Global input stopped.

The measured runs used pytest-qt and PySide6.QtTest with the offscreen Qt platform. Each scenario started with a fresh main window, cache and synthetic telemetry. The fixture supplied 91% CPU, 62% memory, 76 °C CPU temperature, two synthetic processes and no per-core or storage data. The process list used a stub at the psutil boundary. User actions went through visible buttons, search input, column headers and the Qt save dialog. Resize used a window size request. Screenshots show application content only.

## Persona outcomes

A task is complete when its stated outcome was observed. Interactions count clicks, text entries, keyboard chords and resize requests. Reading a rendered page and waiting add zero. Counts cover the primary paths below and exclude independent defect reproductions unless stated.

| Persona | Tasks and results | Completion | Interactions |
|---|---|---:|---:|
| Casual user | Read high CPU and identify QA Renderer on Overview. Locate Run diagnosis under AI Studio. | 2/2 | 1 navigation click |
| Gamer | Read CPU and memory percentages. Find CPU temperature under Sensors. Determine core count from missing data. The last task failed because the displayed count was misleading. | 2/3 | 1 navigation click |
| Developer | Reverse CPU sorting and identify the heavier process. Filter to Renderer, visit Overview, return and clear the retained filter. | 2/2 | 9 actions including two header clicks |
| Troubleshooting user | Generate a local report while socket connections are blocked. Identify the process-specific recommendation. Export and verify the PDF contains the process name and CPU reading. | 3/3 | 5 actions: open AI Studio, run, export, enter path, confirm |
| Unpredictable user | Switch tabs repeatedly during diagnosis and recover the completed report. Run again after completion. Shrink the window. The resize task failed. | 2/3 | 17 actions including a click on the disabled Run control, 12 tab switches and a separate resize attempt |

## Recovery and evidence

- Diagnosis disabled the Run button during processing and enabled export after completion. Switching among Sensors, Overview, Processes and AI Studio during a run preserved its result. A second run completed.
- The offline case blocked socket connections and disabled the external AI integration. Separate runs enabled a fake configured provider, verified its invocation, and raised a request error or a connection reset. Both returned a report labeled Local rules containing QA Renderer. These were provider-boundary simulations. No system network settings were changed.
- The Qt save dialog wrote a temporary PDF. Qt's PDF reader reopened it and extracted the synthetic process name and CPU reading. Visual pagination and the native macOS save sheet were outside this run.
- The process query survived tab navigation. Cross-launch persistence was not measured.
- Foreground desktop startup via the packaged launcher, physical pointer targeting, native edge dragging, actual display scaling, cold-start collector timing, and end-user comprehension could not be evaluated by the fallback. No unrelated processes were terminated or system settings changed. Production source was not modified.

## Reproduce

From the repository root run:

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q testing -ra
```

Set `PCQA_CAPTURE=1` to refresh the five [screenshots](screenshots/). The [tests](test_desktop.py) use strict expected failures for the core count, missing memory bytes and fixed window size. A fix that satisfies one of these checks produces an unexpected pass so its marker can be removed.

Verified run: **7 passed, 3 expected failures** in 10.91 seconds. The five persona paths completed 11 of 13 defined tasks. This small scripted sample does not estimate a population success rate.
