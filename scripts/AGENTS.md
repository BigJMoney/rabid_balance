# Script guidance

Read relevant local Markdown documentation and any agent files in subdirectories before working there. Instructions below apply only to the villager trade generator and its tests.

## Villager trade generator

When working on `generate_villager_trades.py` or `test_generate_villager_trades.py`:

- Read [the trade directory's agent guidance](../docs/trade/AGENTS.md), [roadmap](../docs/trade/PLAN.md), and [README](../docs/trade/README.md) before changing behavior.
- Implement only the requested milestone. Deferred roadmap versions require a finalized specification before implementation.
- Keep workshop CSV inputs unchanged unless the user requests an edit. Report invalid names and unsupported entries instead of fixing or guessing them.
- Preserve Python 3.10 compatibility and the standard-library-only dependency policy for v1. Document any requested dependency or interface changes in the trade README.
- Preserve friendly dependency errors and validation before output mutation, along with generated-file ownership and recovery behavior.
- Run `python -m unittest discover -s scripts -p test_generate_villager_trades.py -v` from the repository root after changing the generator or its tests.
- Keep the trade roadmap's decisions, milestone status, open questions, and validation results current as work progresses.
