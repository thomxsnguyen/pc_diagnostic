# Fix report

Production paths below are relative to `src/pc_diagnostic/`. Test names identify the executable regression in `testing/` or `tests/`. The fixed status is scoped to the documented reproduction.

### Q01 · Quit during diagnosis could abort the process

F01 F07 F11 · P0 · originally critical · **Fixed and verified**

The GUI event loop returned while its child QThread still owned a running task. Join diagnostic and credential-check workers during final GUI teardown.

- Changed `gui/app.py, gui/views/diagnostics_view.py, gui/views/__init__.py`
- Regression evidence: `test_quit_during_diagnosis`
- Verification scope: Verified in an isolated run_gui subprocess with a finite worker. A slow SDK call can delay exit.

### U3 · Unknown memory bytes displayed as 0.0 B

F04 F07 F08 F10 · P1 · originally medium · **Fixed and verified**

Evidence construction supplied zero before byte formatting. Preserve measured zero and render missing bytes as Unavailable in the shared evidence packet.

- Changed `gui/views/diagnostics_view.py`
- Regression evidence: `test_missing_memory_bytes, test_troubleshooter`
- Verification scope: Local report and PDF content path exercised; live model wording varies.

### U4 · Missing I/O displayed as measured capacity and active transfers

F02 · P1 · originally medium · **Fixed and verified**

Card defaults implied availability; absent samples retained text. Summing an empty history series drew zero. Evaluate each field per sample, hide an unknown capacity bar, and break chart paths across gaps.

- Changed `gui/components/io_card.py, gui/components/timeseries_chart.py`
- Regression evidence: `test_missing_io, test_history_gaps_do_not_become_zero`
- Verification scope: Verified on synthetic missing data and existing measured-rate tests.

### U1 · No per-core data displayed as 0 Cores

F03 · P1 · originally medium · **Fixed and verified**

The initial count was zero and an empty sample returned before clearing old cells. Show an unavailable state and remove cells for cores absent from the new sample.

- Changed `gui/components/per_core_grid.py`
- Regression evidence: `test_unknown_core_count, test_missing_sensor_snapshot_degrades_without_exception`
- Verification scope: Actual core count remains unknown when no readings are supplied.

### Q02 · Stale samples looked current and were broadcast on repeated timers

F02 F13 · P1 · originally medium · **Fixed and verified**

The header showed cache occupancy only. Each tick replayed the latest object. Display sample age when stale and emit the sample only once while continuing health and alert ticks.

- Changed `gui/app.py, gui/bridge.py`
- Regression evidence: `test_stale_header, test_duplicate_tick_preserves_health_without_replaying_sample`
- Verification scope: Freshness uses the existing two-second cache threshold.

### Q03 · Empty diagnostic snapshot received a healthy rating

F04 F07 F08 · P1 · originally medium · **Fixed and verified**

Missing percentages defaulted to zero in the evidence and local analyzer. Mark absent readings unavailable, withhold the health score and return an insufficient-data finding when a healthy assessment cannot be made.

- Changed `gui/views/diagnostics_view.py, diagnostics/crew.py`
- Regression evidence: `test_no_utilization_is_inconclusive`
- Verification scope: A warning based on an available measurement can still be reported.

### Q04 · Thermal table accepted fan RPM as degrees and retained stale current temperatures

F05 · P1 · originally high · **Fixed and verified**

Metric prefixes admitted all thermal readings; rows reflected only positive updates. Require Celsius units, clear unavailable current readings, retain session minima and maxima.

- Changed `gui/components/thermal_matrix.py`
- Regression evidence: `test_thermal_dropout_preserves_history_and_excludes_rpm`
- Verification scope: Verified with a 76 °C sample followed by fan RPM. Physical sensor calibration remains untested.

### Q05 · Missing gauges displayed zero or a previous measurement

F03 F04 F05 · P1 · originally medium · **Fixed and verified**

Gauges started at zero and only received updates when their metric was present. Provide an explicit empty gauge value and update the three gauges from each complete snapshot.

- Changed `gui/components/gauge_widget.py, gui/views/overview_view.py`
- Regression evidence: `test_missing_gauges`
- Verification scope: Verified that measured zero survives the same path.

### Q06 · Top-memory banner could identify a smaller process and retain it after dropout

F06 · P1 · originally medium · **Fixed and verified**

The loop selected the last memory entry and only updated labels for nonempty results. Select the largest value and clear missing CPU or memory leaders.

- Changed `gui/views/processes_view.py`
- Regression evidence: `test_process_banner_uses_largest_and_clears`
- Verification scope: Synthetic process ordering and missing data exercised.

### Q07 · A gap in sensor data counted toward continuous high-load debounce

F09 · P1 · originally medium · **Fixed and verified**

Skipping an absent value preserved the pending start time. Reset pending continuity on missing or nonfinite readings; preserve firing incidents until valid recovery.

- Changed `alerts/evaluator.py`
- Regression evidence: `test_missing_reading_interrupts_debounce, test_evaluator_hysteresis_boundary`
- Verification scope: Existing dispatcher tests cover notifications; OS banner appearance was not observed.

### Q08 · Empty provider responses could appear as completed reports

F07 F08 · P1 · originally medium · **Fixed and verified**

The provider return value was converted to text without checking for content. Reject null and blank responses, use local rules, bound model requests, and clear old export controls during reruns.

- Changed `diagnostics/crew.py, gui/views/diagnostics_view.py`
- Regression evidence: `test_empty_model_response_uses_local_report, test_provider_recovers_on_next_request`
- Verification scope: Verified with mocked responses and failures. Arbitrary model advice has no categorical safety guarantee.

### Q09 · PDF export reported success for an invalid destination

F10 · P1 · originally high · **Fixed and verified**

The exporter wrote to a path without checking whether Qt opened or finalized the output. Open a QSaveFile, finalize the writer, commit atomically and show errors in the status label.

- Changed `gui/views/diagnostics_view.py`
- Regression evidence: `test_pdf_invalid_destination, test_troubleshooter`
- Verification scope: Verified a missing parent and a readable successful PDF. Disk-full and native save-sheet scenarios remain untested.

### U2 · Window could not shrink to 1000 × 700

F14 F02 · P2 · originally medium · **Fixed and verified**

MainWindow used a fixed 1280 × 900 size. Keep the default size, allow resizing and place the content stack in a scrolling viewport.

- Changed `gui/app.py`
- Regression evidence: `test_smaller_window, test_main_window_lifecycle_headless`
- Verification scope: Verified Qt client size, rendering, and navigation. Native edge dragging was occluded.

### Q10 · Opening the dashboard imported the full optional AI SDK

F01 F13 · P2 · originally medium · **Fixed and verified**

A module-level import loaded provider machinery before users requested any analysis. Discover the SDK cheaply and import it inside the credentialed provider path.

- Changed `diagnostics/crew.py`
- Regression evidence: `test_startup_defers_optional_ai_sdk, test_installed_client_accepts_dummy_key`
- Verification scope: Cold-process measurements exclude installation, packaging and real device initialization.

### Q11 · Hidden process pages still enumerated processes on the GUI thread

F06 F13 · P2 · originally medium · **Fixed and verified**

The refresh timer started at construction and synchronously enumerated every process. Start polling on show, stop on hide and use one in-flight thread-pool scan. Apply results on the UI thread.

- Changed `gui/views/processes_view.py`
- Regression evidence: `test_hidden_process_page_does_not_scan, test_developer`
- Verification scope: The synthetic two-row UI and hidden view were verified. Large-process-list latency needs field measurement.

### U5 · A single search match was labeled 1 Processes

F06 F14 · P3 · originally low · **Fixed and verified**

The count always used the plural noun. Use singular wording for one match.

- Changed `gui/components/process_table.py`
- Regression evidence: `test_filtered_count, test_developer`
- Verification scope: English singular/plural wording verified.

