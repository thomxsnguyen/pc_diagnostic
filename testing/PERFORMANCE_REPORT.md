# Performance and stability measurements

## macOS thermal-fix release build campaign

The 120.013-second accelerated source-GUI test delivered 6,997 paint events (58.30/s), 17.62% of one CPU core and 111.19 MiB peak RSS. It overlapped other QA work. A separate 10.015-second run after that work ended delivered 62.20 paints/s, 16.62% CPU and 115.56 MiB. CPU and memory exceeded the repository budgets in both; only the second run met the 59-paints/s target.

The native live-collector launch first showed its window at 1.72 s under concurrent load, handled minimize/maximize and measured 13.9% CPU and 136.5 MiB endpoint RSS over the following 10 s. These short runs cannot rule out long-session leaks.

## Current measurements

| Workload | Measured result |
|---|---|
| Native source GUI, live collectors | First visible window check 0.774 s. Minimize and maximize succeeded; subsequent 10 s used 11.2% of one CPU core, ending at 170.8 MiB RSS. |
| Separate live Cocoa session | Actual duration 65.41 s. Ten-second RSS samples (MiB): 169.3, 151.9, 123.2, 122.2, 122.5, 147.2. CPU samples: 8.5%, 7.0%, 5.0%, 4.3%, 3.6%, 4.8%. Six to seven threads. Session exited normally. |
| Accelerated GUI, 16 ms timer | 120.008 s, 7,459 updates and paint events, 62.15 paints/s, 14.74% CPU, 103.64 MiB peak sampled RSS. Frame target passed; CPU and memory budgets failed. |

The previous stress run measured 13.35% CPU and 115.52 MiB. Both runs missed the repository targets of less than 3.5% CPU and less than 85 MiB. They ran on a shared host with concurrent QA workloads, so the difference between runs is insufficient to establish a performance trend. The native sample lengths cannot establish overnight leak freedom.

## Previous measurements

| Workload | Actual interval | Results |
|---|---:|---|
| Native macOS source entry, real collectors | First visible-window check at 0.818 s; subsequent 10 s window | 13.0% process CPU, 182.0 MiB endpoint RSS. Minimize and maximize state changes succeeded. |
| Qt offscreen source entry, real collectors | First visible-window check at 0.665 s; subsequent 10 s window | 6.3% process CPU, 93.8 MiB endpoint RSS. |
| Separate native monitoring session at default refresh | 60.3 s to last measurement | At 10.3, 20.3, 30.3, 40.3, 50.3 and 60.3 s, RSS measured 152.6, 123.6, 121.3, 120.2, 122.0 and 121.0 MiB. CPU measured 8.8, 4.9, 4.8, 5.1, 4.4 and 4.9%. Thread count ranged from six to seven. |
| Offscreen synthetic rapid fluctuations, 16 ms update timer | **120.002 s** | 7,429 updates and 7,429 paint events; 61.91 paints/s, 13.35% CPU, 115.52 MiB peak sampled RSS. |

CPU is process time as a percentage of one logical core. RSS is resident process memory. Source startup timing began inside the Python probe before Qt imports and ended at a visible-window check; it excludes interpreter spawn and does not measure launch-to-first-interactive paint. Cold-cache startup percentiles were not measured. Native startup and offscreen startup are single observations on a shared host with concurrent QA work.

**The accelerated benchmark passed its frame target and failed both resource targets.** The repository checks for at least 59 paints/s, less than 3.5% CPU and less than 85 MiB RSS. Paint events do not measure physical display FPS. The synthetic benchmark publishes at roughly 62 Hz, while the default collector samples about once per second. Use the native session for the closer estimate of normal desktop overhead.

The cache eviction and concurrent-access tests passed. RSS declined after startup and fluctuated over the remaining native samples. A two-minute run and a bounded cache do not establish overnight leak freedom. No measured sample establishes a live network request deadline. The GUI continued accepting navigation during simulated diagnoses, suppressed duplicate starts, and successfully shut down with a delayed worker active.

Reproduce the accelerated benchmark using the command in [test coverage](TEST_COVERAGE.md). For a release baseline, repeat native measurements on idle hardware against the exact distributable and record startup percentiles, overnight RSS, and per-process CPU including helper subprocesses.
