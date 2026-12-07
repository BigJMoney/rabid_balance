# Villager trade documentation and data

- Read [PLAN.md](PLAN.md) and [README.md](README.md) before working in this directory. The plan is the persistent specification and roadmap; the README describes usage, dependencies, input syntax, reports, and errors.
- Keep the plan limited to current project scope, specifications, milestone status, open decisions and remaining acceptance work. Do not append execution logs, run summaries, test-run totals, implementation history or superseded designs. Keep the README aligned with the implemented behavior; individual generation results belong in generated reports.
- Implement only the requested milestone. Future roadmap versions require a finalized specification before implementation.
- Keep workshop CSV inputs unchanged unless the user requests an edit. Invalid names, unsupported features, and anomalies belong in the generator's reports rather than being silently corrected.
- Treat generated configs and reports as generator outputs. Regenerate them with the script when needed; preserve their ownership summary and unrelated files.
- When work also touches the generator or its tests, read [the scripts directory's agent guidance](../../scripts/AGENTS.md) before editing those files.
- Read any additional local agent files before working in subdirectories.
