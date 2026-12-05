# Desktop workflow changes

Overview now distinguishes a missing capacity or rate from an actual zero, including gaps in performance history. The gauges can render an unavailable value. Sensors explains when per-core readings are unavailable. The report preserves that same distinction for memory bytes. A filtered process count uses the singular for one result.

The sidebar and view order stayed familiar. The primary task paths required the same number of user inputs. At 1000 × 700 the sidebar and header remain visible, while the content viewport allows scrolling to lower cards. The default remains 1280 × 900. PDF export remains beside the report and now reports a write failure at the point of use.

| Workflow | Before | After |
|---|---|---|
| Check high CPU and missing I/O | [Overview before](screenshots/before/casual-overview.png) | [Overview after](screenshots/after/casual-overview.png) |
| Read temperature with missing per-core data | [Sensors before](screenshots/before/gamer-sensors.png) | [Sensors after](screenshots/after/gamer-sensors.png) |
| Filter the process table | [Processes before](screenshots/before/developer-filter.png) | [Processes after](screenshots/after/developer-filter.png) |
| Interpret a local diagnosis | [Report before](screenshots/before/offline-report.png) | [Report after](screenshots/after/offline-report.png) |
| Fit a 1000 × 700 workspace | [Resize before](screenshots/before/resize-attempt.png) | [Resize after](screenshots/after/resize-attempt.png) |

The available workflow evidence supported preserving the existing navigation. Human comprehension, assistive technology, and zoomed or high-contrast desktop use still need direct testing.
