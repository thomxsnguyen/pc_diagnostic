# PC Diagnostic documentation

## Use the monitor

- [Desktop walkthrough](demo/walkthrough.gif)
- [Terminal dashboard and keyboard controls](guides/dashboard.md)
- [Configuration, environment variables and logs](guides/configuration.md)
- [Troubleshooting sensors and permissions](guides/troubleshooting.md)

## Build and release

- [Delivery checklist, validation results and open release blockers](delivery/checklist.md)
- [Build and package the application](delivery/build_and_packaging.md)
- [Runtime privacy and credential checks](delivery/runtime_privacy.md)

## Understand the implementation

- [System architecture](architecture/architecture.md) and [desktop UI architecture](architecture/ui_architecture.md)
- [Telemetry data model](architecture/data_model.md), [hardware providers](architecture/providers.md) and [collector and cache](architecture/collector_and_cache.md)
- [Alert evaluation](architecture/alerting.md) and [diagnostic reports](architecture/diagnostics.md)

## Planning and interview preparation

- [Original project plan](plans/project_plan.md)
- [Desktop UI implementation plan](plans/ui_implementation_plan.md)
- [Credential management implementation plan](plans/secure_ai_credentials_implementation_plan.md)
- [Interview study guide (PDF)](interview/pc_diagnostic_interview_guide.pdf). Its generator uses ReportLab and PyMuPDF and writes page previews to the ignored build directory.
