# Runtime privacy before release

## Scope and acceptance criteria

1. Keep diagnostic and alert logs available locally. Remove the two generated files from the Git index, ignore future copies, and review existing log history without printing private values.
2. Resolve the selected provider's vault credential, falling back to its environment variable. Pass the result directly to that provider's model client. A concurrent sensor read must never receive a vault token.
3. Exclude supported AI credentials already present in the launch environment from sensor, hardware-identification and desktop-notification subprocesses. Preserve ordinary OS environment settings needed by those tools.
4. Exercise success and fallback paths using dummy credentials. Check prompt contents, logging and a child process during diagnosis. Repeat packaged-app checks on each release platform.

## Implementation and evidence

The two runtime log names are ignored and their removal from the Git index is staged. Local copies remain available. A read-only scan covered 38 distinct historical log blobs reachable from local Git refs and both working copies. Thirty of the 40 inputs contained a user-directory path. The scan found zero matches for common provider-key prefixes, bearer headers or assignments to the three supported API-key variables. Pattern matching cannot establish that every value is safe to share. Existing commits still contain the historical logs. Before making the full history public, review the paths and decide whether historical cleanup is warranted. Rotate a credential if a subsequent review identifies one.

The diagnostic runner passes the resolved key directly to a provider-specific CrewAI model. A shared environment filter removes OpenAI, Gemini, Anthropic and Google API-key variables from the app's explicit hardware and notification subprocesses. This filter covers those named credentials only. Use the OS vault when configuring a key in the application.

The regression suite uses fake model clients and dummy tokens. On macOS, a real child launched through the sensor provider during a diagnostic verified that all four key variables were absent and an ordinary environment variable survived. Both success and failure paths exercise the existing local fallback and credential handling tests. Reproduce from the project root:

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
git ls-files -- pc_diagnostic.log pc_diagnostic_alerts.log
git check-ignore -- pc_diagnostic.log pc_diagnostic_alerts.log
```

The file listing should be empty and the ignore check should list both files. Rebuild installers before distributing these changes. Packaged Windows and macOS checks and live authenticated provider calls remain pending.
