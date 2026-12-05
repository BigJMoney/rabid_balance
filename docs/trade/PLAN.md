# CSV-to-CVT generator: specification and version roadmap

Last updated: 2026-12-05. Current version: **v1.0, implemented and verified offline**. In-game loading remains pending.

## How to continue

Read this document and [README.md](README.md) before working on the generator. Treat this as the persistent project reference across chats. Update milestone status, decisions, open questions, and verification results after relevant work; keep it self-contained. Implement only the requested milestone. Finalize future milestone specifications with the user before implementing them.

The generator is [scripts/generate_villager_trades.py](../../scripts/generate_villager_trades.py); its focused suite is [scripts/test_generate_villager_trades.py](../../scripts/test_generate_villager_trades.py). Root `AGENTS.md` directs future work to local agent files and relevant Markdown documentation; [this directory's guidance](AGENTS.md) and [the scripts directory's guidance](../../scripts/AGENTS.md) contain the trade-specific instructions. The original workshop CSV is `Custom Villager Trades (1.21.1) - 3. Sorted Output.csv` in this directory. Never edit it or future input exports without a user request.

## V1: settled specification

Goal: generate usable ordinary-item CVT profession configs from a potentially malformed workshop CSV, and give the user a complete list of skipped entries to fix upstream.

- Python 3.10+, standard library only. Required inputs are the UTF-8/BOM CSV and a nonempty JSON list of namespaced registry IDs. No runtime network, mod source checkout, Minecraft, or Java dependency.
- CLI: required `--csv`; `--item-ids` defaults to the repository's `docs/loot_docs/minecraft_item_ids.json`; `--output-dir` defaults to repository `config/custom_trades` for profession JSONs; `--report-dir` defaults to `docs/trade` for `skipped_rows.csv` and `summary.txt`; `--max-trades` defaults to 2. Do not create a `generated` subfolder.
- Preserve the existing seven trade columns. Ignore `Completed` and other metadata. Ignore empty trade scaffolds, without treating checkbox state as a readiness gate.
- Item grammar is `[quantity or inclusive range] item_id`. Missing quantity means 1; missing namespace means `minecraft:`. Accept hyphens and en dashes. Never correct item names, aliases, or namespaces.
- Check every item against the supplied registry. A stale registry is corrected by supplying a fresh export, not by weakening validation.
- Support up to two inputs separated by `+`, with a single output. Preserve source order, duplicate trades, prices, uses, experience, and multipliers.
- Support the 13 vanilla trading professions and levels 1–5. Require positive counts/uses, nonnegative integer XP, and finite nonnegative multipliers within Java's supported numeric bounds. Reject air as an empty trade item.
- Collect all independently detectable issues per populated row, then skip the whole row. Keep generating other valid rows. Report placeholders, partial rows, malformed values, unknown names, unsupported syntax, and anomalous multiple outputs.
- Defer enchantments, stews, effect-bearing potions/arrows, variant selection, dyed gear, and explorer maps. Do not silently discard metadata to create a different trade. Concrete registered colors such as `white_wool` and ordinary items such as `enchanted_golden_apple` are supported.
- Follow CVT source commit `5e4668190fef4477332045607cc675404157d083`: `amountRange` is an inclusive offset. `17-34 emerald` maps to amount 17, amountRange 17. Fixed counts omit amountRange. README records the disagreement with the wiki.
- Output one nonempty profession JSON directly under `config/custom_trades`, with `removeOtherTrades: true` and the selected maximum trades per level. Place the two reports directly in `docs/trade`, alongside the existing inputs and docs.
- Report every issue with logical CSV row number (header = 1), profession, level, field, original value, reason code, and explanation. `summary.txt` records row counts, issue counts, input/source metadata, both output directories, profession counts, and generated basenames as readable `label: value` lines and indented sections, following the existing loot classification text report. Keep the generator marker, matching directory declarations, and final generated-files section usable for ownership checks.
- Check required dependencies and parse the entire CSV before touching outputs. Expected fatal input/output errors are friendly, actionable, and traceback-free. Row skips return successful completion; fatal errors return nonzero.
- Use deterministic output and recorded ownership across both directories. Remove only stale generator-owned files, reject unsafe paths and unowned conflicts, preserve unrelated files, and stage beside each destination so replacement and rollback work across drives.
- When no current summary exists, recognize legacy text or JSON summaries directly in the report directory or its former `generated` subfolder. Migrate only their validated generator-owned files, restore them if writing fails, and remove legacy directories only if empty after success. Subsequent runs use the new text report's directory declarations and basenames for ownership.

The registry was treated as Git-ignored during initial planning, but inspection at implementation time confirmed the snapshot is now tracked. README reflects the current repository state and still treats it as a required external runtime input that may need to be supplied separately. No registry contents or Git tracking were changed by this implementation.

## Milestones

| Version | Status | Intended capability | Decisions required before implementation |
| --- | --- | --- | --- |
| V1 | Implemented; offline checks passed | Ordinary item trades, quantity ranges, two inputs, diagnostics, dependency checks, docs | None for the implemented scope; in-game verification pending. |
| V2 | Deferred; order provisional | Enchanted gear and books | Pools, allowed/blocked enchantments, levels, selection behavior, and pricing. |
| V3 | Deferred; order provisional | Boats, colored variants, dyed equipment | Explicit groups, which boat types, selection/weighting, and color syntax. |
| V4 | Deferred; order provisional | Suspicious stews, potions, tipped arrows | Effect syntax, durations, supported effects, metadata validation, and randomization. |
| V5 | Deferred; order provisional | Explorer maps | Verify the chosen CVT build can generate maps; define destinations and output data. |

Milestone numbers are a working roadmap, not authorization to implement deferred features or a finalized feature order. Modded professions and broader arbitrary item-data support have no scheduled version.

Keep the dye pair pack and both fisherman cooking trades classified as anomalous entries. The user plans to remove the fisherman trades from a subsequent CSV. Do not reverse them automatically or invent a multi-output workaround.

## Stew research retained for V4

Proposed explicit syntax (not accepted by v1):

```text
3 suspicious_stew (effect=night_vision;duration=100t)
```

`100t` means 100 game ticks (five seconds at 20 ticks/second). The syntax remains a proposal; the user explicitly chose to defer all stew conversion.

Vanilla 1.21.1 expert farmer trade code offers one stew for one emerald, with 12 maximum uses, 15 villager XP, and a 0.05 price multiplier. The pool contains these six effect/duration variants:

| Effect ID (minecraft namespace) | Ticks | Seconds |
| --- | ---: | ---: |
| night_vision | 100 | 5 |
| jump_boost | 160 | 8 |
| weakness | 140 | 7 |
| blindness | 120 | 6 |
| poison | 280 | 14 |
| saturation | 7 | 0.35 |

Verified during planning by inspecting the cached official 1.21.1 server classes with Mojang mappings: `VillagerTrades`, `VillagerTrades$SuspiciousStewForEmerald`, and `MobEffects`. These cached Java files are research inputs only, not generator dependencies.

Stew variants use the same item ID with effect data attached. The inspected [CVT TradeItem source](https://github.com/DraconicArcher/CustomVillagerTrades/blob/5e4668190fef4477332045607cc675404157d083/src/main/java/uk/co/dotcode/customvillagertrades/trades/TradeItem.java) writes a stew effects component from each effect key and duration; its stew path does not use an amplifier. It does not infer the vanilla trade duration from the effect name. A future implementation must choose explicit durations or a documented vanilla-duration table rather than silently inheriting an incidental mod default.

## Acceptance and verification log

V1 acceptance covers namespace/count defaults; registry membership; inclusive ranges and invalid bounds; two inputs; rejection of multiple outputs; deferred features; malformed numbers and rows; empty scaffolds; BOM input; duplicates and source order; complete diagnostics; and deterministic, nonempty profession configs.

Dependency/output acceptance covers missing inputs and the default registry, invalid registry structure/encoding, unreadable files, missing/duplicate CSV headers, malformed quoting, actionable CLI failures, unchanged prior outputs after failure, separate default and overridden destinations, readable text summaries, safe ownership validation, migration from legacy generated folders and JSON summaries, preservation of unrelated files, stale-file cleanup, and rollback across output directories after failure.

2026-12-05:

- Implemented the generator, focused tests, README, persistent roadmap, and root agent guidance.
- Moved trade-specific agent instructions into local `AGENTS.md` files in `scripts/` and `docs/trade/`; root guidance now describes directory-based instruction and Markdown discovery.
- Ran `python -m unittest discover -s scripts -p test_generate_villager_trades.py -v`: **19 tests passed**.
- Ran the CLI against the original CSV and current 4,532-item registry snapshot: **325 input rows; 129 generated trades across 13 professions; 96 skipped populated rows; 100 ignored scaffolds; 159 diagnostics**. This matches the planned trade/row baseline exactly.
- Verified each emitted item's membership in the supplied registry, JSON parsing, source CSV preservation, deterministic reruns, and generated-file ownership behavior through tests.
- Replaced the JSON summary with readable `summary.txt`, following `resolved_loot_v10_report.txt` formatting. Added safe migration of legacy ownership data, text ownership checks, and migration rollback coverage. Updated the README and CLI output.
- Reran the focused suite after the text-report change: **23 tests passed**. Regenerated the existing output, removed its owned legacy `summary.json`, and verified that the 13 profession configs, skipped-row report, and input CSV were byte-for-byte unchanged. Counts remain at the original baseline.
- Split the default destinations: profession JSONs now go directly to repository `config/custom_trades`; `summary.txt` and `skipped_rows.csv` go directly to `docs/trade`. Added `--report-dir`, explicit directory ownership declarations, and staging/rollback across directories. The focused suite now has **27 passing tests**, including legacy-folder migration, default destinations, unrelated-file preservation, and report-staging failure.
- Migrated the existing generated output to those destinations. All 13 JSON files, the skipped-row report, and the input CSV retained identical contents. Removed the now-empty `docs/trade/generated` tree; generation counts remain unchanged.
- In-game loading and gameplay behavior: **pending**. A compatible runnable CVT instance is not part of this repository workflow. Recheck the source contract if targeting a different mod build.

Next work: review `skipped_rows.csv` in this directory, fix item names and other source-data issues in the CSV generation process, and rerun with the new export. Do not start a deferred feature milestone without a user request and its finalized specification.
