# Performance comparison

| Measurement | Original | Remediated | Conditions |
|---|---:|---:|---|
| Fresh interpreter to shown main window and one processed event cycle | 2.244 s | 0.367 s | Synthetic main window, offline engine, offscreen Qt |
| Run diagnosis click to re-enabled Run button | 53 ms | 79 ms | Same synthetic sample, local rules, 10 ms observation interval |
| Process CPU | 19.99% | 16.17% | Repository GUI benchmark at a 16 ms timer interval |
| Maximum sampled process RSS | 329.16 MiB | 115.91 MiB | Same benchmark |
| Chart paints per second | 61.75 | 62.25 | 309 paints over 5.004 s before, 312 over 5.012 s after |

Each column is a single observed run. The short local diagnosis took longer in the final timing run. These timings establish neither a latency distribution nor a production SLA. The startup probe starts immediately before application imports, includes Qt construction and initial event processing, and excludes OS process spawning, installer launch, and hardware discovery. Frame and resource measurements are for a synthetic high-refresh workload. The benchmark sampled RSS once per update.

The benchmark satisfies its 59 FPS floor. Both runs exceed its CPU target of 3.5% and memory target of 85 MiB. The optional AI SDK is now excluded from the dashboard startup import path, and a hidden process page no longer polls the OS. The benchmark exercises the combined changes and cannot apportion their contributions.

Run the resource benchmark from the repository root:

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python tests/gui_performance_check.py --duration 5
```

Cache and chart histories use bounded deques. Their bounds and the cache's lock are covered by code review and existing tests. Five seconds of peak RSS is insufficient to establish long-session memory behavior.
