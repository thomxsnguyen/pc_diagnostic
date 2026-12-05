# Usability findings and priorities

1. **Use a consistent unavailable state across Overview, Sensors and exported reports.** A casual user sees an active network, a gamer sees zero cores and a troubleshooter sees zero bytes used. These are three manifestations of missing telemetry being displayed as a real measurement. Address the report first because its values can travel beyond the session. Preserve genuine zero readings and distinguish them from absent inputs. See [U3, U1 and U4](BUG_REPORT.md).
2. **Support smaller workspaces.** The unpredictable user could leave and return to a running diagnosis, but could not shrink the window. Make the main view resizable and verify navigation, report scrolling and export at 1000 × 700. See [U2](BUG_REPORT.md).
3. **Correct the process-count wording.** Search narrowed two rows to one and retained the query after a round trip to Overview. Singular wording would align the count with the table. See [U5](BUG_REPORT.md).

The offline recommendation named the synthetic CPU-heavy process and advised checking whether the work was expected, then comparing another sample. This gave the troubleshooter a concrete next action. The Overview also placed CPU load and the highest-CPU process on the same page. These are observations about the displayed information. No human comprehension or time-to-discovery study was performed.
