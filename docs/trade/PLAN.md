# CSV-to-villager-trades generator: specification and version roadmap

Last updated: 2026-12-06. **V1 targets VillagersTradingPlus 1.1.1 for NeoForge / Minecraft 1.21.1 and is implemented and verified offline.** In-game validation remains pending. The former CVT implementation and reports remain as byte-verified backups.

## Current direction: VillagersTradingPlus V1

The user selected VillagersTradingPlus after reviewing replacement candidates because CVT cannot preserve vanilla's enchantment-dependent pricing through its JSON format. V1 has been rewritten from scratch for ordinary fixed-count trades using the new CSV headers. MoreJS remains an available fallback for future requirements; no runtime integration was added in V1.

- Preserve the `.cvt_v1.bak` generator, test module and reports until the user deletes them after testing. Do not overwrite or automatically remove those backups or old CVT configs.
- Generate directly into the existing datapack's `data/villagertradingplus/default_villager_trades/` directory. The similarly named `vanilla_trades` directory contains reference templates, not active replacement definitions. No separate staging datapack or new pack metadata is needed.
- Keep validation, complete skip/report diagnostics, friendly dependency failures, deterministic output and safe ownership/rollback. Mod configuration and stack-limit verification remain manual.
- Keep enchanted/native-pricing rows and the remaining V2–V5 features deferred. Do not reinterpret descriptive price ranges as independent random counts or infer base prices from their endpoints.

## How to continue

Read this document and [README.md](README.md) before working on the generator. Treat this as the persistent project reference across chats. Update milestone status, decisions, open questions, and verification results after relevant work; keep it self-contained. Implement only the requested milestone. Finalize future milestone specifications with the user before implementing them.

The generator is [scripts/generate_villager_trades.py](../../scripts/generate_villager_trades.py); its focused suite is [scripts/test_generate_villager_trades.py](../../scripts/test_generate_villager_trades.py). The user's reference to `test_update_villager_trades` meant this existing test module. Root `AGENTS.md` directs future work to local agent files and relevant Markdown documentation; [this directory's guidance](AGENTS.md) and [the scripts directory's guidance](../../scripts/AGENTS.md) contain the trade-specific instructions. The current input is `custom_trades.csv` in this directory. Never edit it or future input exports without a user request. The older filename mentioned in the historical log identifies the original export, not the current input.

## VillagersTradingPlus V1: settled specification

- Target VillagersTradingPlus **1.1.1 for NeoForge / Minecraft 1.21.1**, pinned to source commit [`eb1913f721dd9c0b7f349098d71f342ed164d6f8`](https://github.com/finallion/VillagersTradingPlus/tree/eb1913f721dd9c0b7f349098d71f342ed164d6f8). The new generator and test module were authored as fresh files after archiving the old files; they do not import or wrap the CVT implementation.
- Python 3.10+, standard library only. Execution dependencies are the UTF-8/BOM CSV and a nonempty JSON list of lowercase namespaced item IDs. No runtime network, Java/Minecraft installation, source checkout or stack-limit export is required. README enumerates each dependency, format, default and override.
- CLI: required `--csv`; registry default `docs/loot_docs/minecraft_item_ids.json`; final JSON directory default `sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades`; reports default `docs/trade`. Retain `--item-ids`, `--output-dir` and `--report-dir`, with repository-anchored defaults and working-directory-relative explicit paths.
- Remove `--max-trades`. The user manages `trade_offers_per_level` in VillagersTradingPlus's own configuration; its default is two. Do not read or modify that configuration.
- Required headers: `profession,trade_level,buy,reward,max_uses,villager_experience,price_multiplier`. Permit reordered/trimmed headers and ignored extra metadata such as `Completed`; no legacy aliases. Empty trade scaffolds and blank records are ignored; partially populated, short and long records are diagnosed.
- `buy` is what the player gives; `reward` is what the villager gives. Accept `[positive integer] item_id`, default quantity one, default namespace `minecraft:`. Require exact item-registry membership and reject air. Never repair names, substitute items or infer another namespace.
- Support 13 vanilla trading professions and levels 1–5. Quantities/uses are positive Java 32-bit integers; XP is a nonnegative Java 32-bit integer; multipliers are finite and nonnegative within Java float bounds. Preserve counts without vanilla stack-size assumptions or item-component overrides. KubeJS-adjusted limits are a runtime concern.
- Preserve order and duplicates within each tier. Generate one nonempty file per profession, including all five ordered tier arrays. A one-input trade uses `villagertradingplus:buy_item` with `buy` and `reward`; a two-input trade uses `villagertradingplus:multi_input` with ordered `input_a`, `input_b` and `sell`. Stack fields are `item` and `count`; all three trade settings are explicit. Do not infer a currency or emit CVT fields.
- Parse ranges enough to report `unsupported_range`, including equal-bound ranges and both hyphen/en-dash forms. Also report independently invalid numeric bounds and unknown IDs. Never sample, expand, truncate or derive native pricing from a range.
- Defer enchantment/native-pricing rules, selection groups, dyed equipment, effect data and explorer maps. Keep placeholders, unsupported annotations, pair packs and multiple-output anomalies skipped. Explicit registered colors, concrete boats and ordinary registered items with special-looking names remain ordinary items.
- Collect every independently detectable issue per populated row before skipping it. Preserve the seven diagnostic fields: logical CSV row, profession, level, field, original value, reason code and explanation. A quoted multiline cell is one logical record. Row skips do not abort the run.
- Write profession JSONs directly to the final directory in the existing datapack. Keep `skipped_rows.csv` (UTF-8/BOM) and readable `summary.txt` directly in the report directory; create no `generated` folder, ZIP, extra datapack or `pack.mcmeta`.
- The summary records the `vtp-v1` ownership format, backend/version/source, inputs, both destinations, counts, profession/issue totals and owned basenames. No timestamp. Require matching ownership and directories, reject conflicts/unsafe paths/links/junctions/input collisions, and replace/remove only owned outputs. Preserve backups and unrelated files.
- Preflight dependencies and the entire CSV before mutation. Stage temporary replacement files beside each destination, back up originals, commit the summary last, and roll back ordinary failures across both destinations. Retain recovery backups with actionable paths if rollback itself fails. This is write safety, not a staging datapack or deployment step.
- Do not automatically migrate CVT schemas/layouts. Active recognized CVT reports require archiving or a fresh report directory. During the rewrite the two old reports were archived alongside the source/test backups, each using the `.cvt_v1.bak` suffix with byte verification.
- Expected failures identify the file, problem and correction without tracebacks. Exit 0 for successful processing, including all-skipped runs; 1 for fatal dependency/output failures; 2 for argument errors.

## CVT V1: reference implementation specification

This section documents the archived CVT-specific implementation for historical comparison. Its field names, range conversion, output locations and migration behavior do not describe the active VTP generator.

Original goal: generate usable ordinary-item CVT profession configs from a potentially malformed workshop CSV, and give the user a complete list of skipped entries to fix upstream.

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
| V1 | Implemented; offline verification passed | Ordinary-item CSV conversion to VillagersTradingPlus, validation, reports and safe regeneration | In-game loading, purchases and KubeJS-adjusted stack behavior remain pending. |
| V2 | Deferred; design not finalized | Enchanted gear and books | Finalize native-pricing CSV syntax, base costs, pools, allowed/blocked enchantments, levels and overrides; verify the chosen behavior in-game. |
| V3 | Deferred; order provisional | Boats, colored variants, dyed equipment, banner patterns | Explicit groups, which boat types, selection/weighting, and color syntax. |
| V4 | Deferred; order provisional | Suspicious stews, potions, tipped arrows, ominous potions | Effect syntax, durations, supported effects, metadata validation, and randomization. |
| V5 | Deferred; order provisional | Explorer maps | Verify the selected backend can generate maps; define destinations and output data. |

Milestone numbers are a working roadmap, not authorization to implement deferred features or a finalized feature order. Modded professions and broader arbitrary item-data support have no scheduled version.

Keep the dye pair pack and both fisherman cooking trades classified as anomalous entries. The user plans to remove the fisherman trades from a subsequent CSV. Do not reverse them automatically or invent a multi-output workaround.

## V2 research: enchantment pricing limitation

Investigated on 2026-12-05 after the user questioned the wiki's fixed emerald requests. The inspected CVT source remains at commit `5e4668190fef4477332045607cc675404157d083`, also the repository's current `master` head at the time of inspection.

Confirmed limitation: CVT's JSON trade pipeline does not call vanilla's enchanted-book or enchanted-equipment trade generators and does not derive emerald cost from the selected enchantment. [`MyTradeConverted.getOffer`](https://github.com/DraconicArcher/CustomVillagerTrades/blob/5e4668190fef4477332045607cc675404157d083/src/main/java/uk/co/dotcode/customvillagertrades/trades/MyTradeConverted.java) creates the request stack and enchanted output separately, then uses the request stack's count for the emerald cost. [`EnchantmentResolver.resolve`](https://github.com/DraconicArcher/CustomVillagerTrades/blob/5e4668190fef4477332045607cc675404157d083/src/main/java/uk/co/dotcode/customvillagertrades/trades/EnchantmentResolver.java) returns an enchantment and level, without price information.

- `amount` fixes the request count; `amountRange` randomizes it independently. A request such as `5-64 emerald` does not reproduce vanilla book pricing or correlate the cost with the rolled enchantment.
- `priceMultiplier` controls ordinary merchant price adjustments, not enchantment generation pricing. The wiki's `priceModifier` describes a manually configured per-alternative adjustment, not a vanilla price calculator; the inspected active `MyTradeConverted` path does not apply that field.
- CVT's random resolver chooses compatible registered enchantments subject to its blacklist. It does not automatically use vanilla's `tradeable` book pool or the equipment enchanting algorithm and `on_traded_equipment` pool. Matching native behavior requires more than a price range.

Verified the following normal vanilla 1.21.1 behavior against the cached official server classes with Mojang mappings (`VillagerTrades$EnchantBookForEmeralds` and `VillagerTrades$EnchantedItemForEmeralds`) and the vanilla enchantment tags:

```text
enchanted book:
  L = selected enchantment level
  base price = 2 + 3*L + random integer from 0 through 4 + 10*L
  double that price if the enchantment is in minecraft:double_trade_price
  cap at 64 emeralds

enchanted equipment:
  P = random enchanting power from 5 through 19
  enchant the item using the native enchanting helper and on_traded_equipment pool
  base price = min(64, configured base emerald cost + P)
```

Normal book price ranges before merchant adjustments include level I: 5–19, level III: 11–45, and level V: 17–64. Vanilla `double_trade_price` includes the treasure tag; Mending I therefore has a base price range of 10–38. Ordinary demand/reputation discounts are separate and apply afterward. These Java classes and data exports are research inputs, not added dependencies of the Python v1 generator.

The following runtime approaches were considered before the decision to replace CVT. They are retained as research context; the next V1 specification must target the selected replacement or MoreJS solution:

- Reuse vanilla `ItemListing` generators through a verified KubeJS/MoreJS integration or a small runtime adapter. This is the most faithful candidate because vanilla selects the enchantment and corresponding price together. Check custom XP/uses/multiplier requirements and CVT's clearing/registration order: CVT currently uses `removeOtherTrades: true`, so an add-on's trades must not be cleared afterward.
- Extend CVT with an explicit vanilla trade-generation mode or equivalent price-coupled runtime behavior.
- Deliberately choose explicit enchantment/level entries with configured prices or ranges. This would need its own specification, including pool weighting and doubled/capped price distributions; do not present it as automatic native generation.

The existing `scripts/kubejs/server_scripts/villager_trades.js` contains a native `EnchantBookForEmeralds` call, currently commented out while testing CVT. It is useful integration context, not a currently active solution. No script logic, trade configs, or commented-out callbacks were changed during this investigation.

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
- The user decided to replace CVT and revisit V1 and the supplied CSV. Backend selection is pending with the user; MoreJS remains an available fallback. Retained the CVT implementation and research as reference material and updated the current roadmap direction.
- In-game loading and gameplay behavior: **pending**. A compatible runnable CVT instance is not part of this repository workflow. Recheck the source contract if targeting a different mod build.

2026-12-06:

- Implemented the user-approved fresh V1 rewrite targeting VillagersTradingPlus, retaining the old script and test module as `.cvt_v1.bak` files rather than patching or importing them. Archived the old text summary and skipped-row report with the same suffix; verified all four backup hashes before and after generation. The user will remove backups before committing after testing.
- Added the new snake_case CSV contract and direct final output into the existing `rabid_balance` datapack's `data/villagertradingplus/default_villager_trades` directory. Left the existing `pack.mcmeta` untouched. Removed `--max-trades` and documented manual trade-count settings. No mod config or KubeJS script was changed.
- The current CSV and 4,532-ID registry produced **323 input rows; 129 generated trades across 13 professions; 94 skipped populated rows; 100 ignored scaffolds; 168 diagnostics**. The 129 trades comprise **127 `buy_item` and two `multi_input` definitions**. The baseline matches the old parser's valid/skipped rows for this export; the 13 additional diagnostics explicitly report deferred ranges, accounting for the change from 155 to 168.
- Ran `python -B -m unittest discover -s scripts -p test_generate_villager_trades.py -v`: **30 tests run; 29 passed; one real-symlink test skipped because this Windows host does not permit creating links**. A separate simulated Windows reparse-point rejection test passed. The new current-CSV integration test ran, unlike the historical test for the removed original filename.
- Tests cover both trade shapes, tier placement, defaults, BOM/reordered headers, preserved quantities and duplicates, complete diagnostics/logical row numbers, deferred ranges/features, missing/invalid/unreadable dependencies, absent default registry, CLI errors, deterministic reruns, safe ownership/stale cleanup, unrelated-file preservation, transactional rollback and retained backups after restoration failure.
- Verified every generated JSON parses, every emitted item is present in the supplied registry, the output schema has no CVT fields, and reports account for all rows. Checked the source CSV, registry and pack metadata against their original hashes; all remain unchanged. Backups remain intact and outside output ownership.
- In-game loading, actual purchases and KubeJS-adjusted stack behavior remain **pending**. Offline stack-limit validation and a runtime metadata export were explicitly excluded from V1. V2–V5 remain deferred; no native pricing or special item-data generation was added.

Next work: test the existing datapack in the target VillagersTradingPlus/NeoForge instance, inspect the reports and correct source-export issues as desired. The user will remove the CVT backups after testing. Finalize a future milestone's design only when requested; do not expand V1 automatically.
