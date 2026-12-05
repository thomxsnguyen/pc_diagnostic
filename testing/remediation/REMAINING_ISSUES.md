# Readiness and next validation

**Ready for a supervised macOS external usability pilot using synthetic data.** The core workflows pass in Qt, the original findings no longer reproduce, and the quit-time crash has an isolated regression. General release and Windows readiness still require platform evidence.

1. **P01 · Deferred · Performance.** The measured CPU and resident memory exceed the repository's benchmark targets. Profile paints and allocation growth at the normal refresh interval and at 60 Hz. Run a long session, repeated provider requests and a large synthetic process list before setting a release budget.
2. **Verify the packaged desktop experience on clean macOS and Windows machines.** Exercise dragging, scaling, keyboard and screen-reader navigation, tray exit, OS notifications, thermal sensor availability and native save dialogs. The foreground ownership check blocked native PyAutoGUI input here. No native UI failure was inferred from that environmental limitation.
3. **Exercise slow and heterogeneous providers in staging.** Request timeout, empty response and reconnection are covered with mocks. A request timeout and bounded agent iteration do not establish a hard end-to-end cancellation deadline across SDK retries. Shutdown waits for in-flight work. Content validation detects empty responses; real-model semantic accuracy and safe recommendations still require review.
4. **Extend telemetry and export fault coverage.** Check physical sensor calibration, a slowly configured collector versus the fixed stale threshold, and large or changing sensor inventories. Exercise disk-full errors, ACL restrictions, and multi-page reports visually in native PDF readers. Invalid-path failure and PDF text integrity were verified locally.
5. **Run a human comprehension study.** Observe whether users can distinguish unavailable readings, local rule-based assessment and provider interpretation. The gamer task still requires core-count evidence that was deliberately omitted from the fixture.

Items 2–5 are outstanding validation work or limitations. They are not observed product failures in this run.
