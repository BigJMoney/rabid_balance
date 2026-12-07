# Custom trades project plan

## Scope and document purpose

Generate VillagersTradingPlus trade definitions from the workshop CSV and maintain a local snapshot of the published Google Sheets tab. Target **VillagersTradingPlus 1.1.1 for NeoForge / Minecraft 1.21.1**, using source commit [`eb1913f721dd9c0b7f349098d71f342ed164d6f8`](https://github.com/finallion/VillagersTradingPlus/tree/eb1913f721dd9c0b7f349098d71f342ed164d6f8) as the format contract.

This document contains the current specification, milestone scope, unresolved design decisions and remaining acceptance work. Keep execution logs, command transcripts, test-run totals, implementation history and superseded designs out of it. [README.md](README.md) covers usage and dependencies; generated reports describe individual generation runs.

Implement future milestones only after their design is finalized with the user. MoreJS remains an available option if the selected mod cannot support an agreed requirement.

## Roadmap

| Version | Status | Intended capability | Decisions or validation remaining |
| --- | --- | --- | --- |
| V1 | Implemented; runtime acceptance pending | Ordinary fixed-count trades, CSV updater, validation, reports and safe regeneration | In-game loading, actual purchases and KubeJS-adjusted stack behavior. |
| V2 | Implemented; runtime acceptance pending | Randomly enchanted equipment and books with native pricing | In-game enchantments, prices, purchases and KubeJS interactions. |
| V3 | Deferred; order provisional | Boats, colored variants, dyed equipment and randomly selected banner-pattern items | Explicit groups, eligible variants, selection, weighting and color syntax. |
| V4 | Deferred; order provisional | Suspicious stews, potions, tipped arrows and ominous bottles | Effect syntax, durations, amplifiers, validation and randomization. |
| V5 | Deferred; order provisional | Explorer maps | Backend support, destinations and output data. |

Explicit enchantments, custom book pools and per-trade enchantment restrictions are possible future features with no scheduled version; they are outside V2. Modded professions and broader arbitrary item-data support also have no scheduled version. V3 banner-pattern selection means selling a randomly chosen pattern item; randomly decorated banners are outside the scope.

## Shared generator and ordinary-trade contract

### Inputs and interface

- Use Python 3.10+ and the standard library only. Required inputs are a UTF-8/BOM CSV and a nonempty JSON list of lowercase namespaced item IDs. Generation requires no network, Minecraft installation, Java, source checkout or stack-limit export.
- Script: `scripts/generate_villager_trades.py`. Require `--csv`; declare `ITEM_IDS_PATH`, `OUTPUT_DIR` and `REPORT_DIR` inside the generator. Provide no registry/output/report path flags or `--max-trades` option.
- Configured registry: `docs/loot_docs/minecraft_item_ids.json`. Final JSON directory: `sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades/`. Report directory: `docs/trade/`. Change these through the generator's declarations.
- Anchor configured project paths to the repository containing the script. Resolve a relative CSV argument against the working directory.
- Require headers `profession,trade_level,buy,reward,type,max_uses,villager_experience,price_multiplier`. Support reordered headers and surrounding header whitespace; reject missing or duplicate headers. Ignore extra columns, including `Completed`; support no legacy aliases.
- Preserve the CSV during generation. Corrections belong in the source sheet or a user-requested CSV edit, never inferred substitutions.

### Trade parsing and validation

- For empty-type ordinary trades, interpret `buy` as what the player gives and `reward` as what the villager gives. Accept `[positive integer] item_id`, defaulting quantity to one and namespace to `minecraft:`. Enchanted types use the field meanings specified below.
- Require exact registry membership and reject air. Never repair item names or infer another namespace.
- Support the 13 vanilla trading professions and levels 1–5. Quantities and uses must be positive Java 32-bit integers; XP must be a nonnegative Java 32-bit integer; price multipliers must be finite, nonnegative and within Java float bounds.
- Preserve quantities without enforcing vanilla stack limits or injecting item components. The installed pack and KubeJS determine effective limits.
- Permit at most two inputs separated by `+`, in source order, and one output. Preserve duplicate trades and source order within each tier.
- Ignore blank records and scaffolds with empty `buy`, `reward`, `max_uses`, `villager_experience` and `price_multiplier`. Diagnose short/long records and incomplete populated rows.
- Recognize hyphen/en-dash ranges, including equal-bound ranges, and report them as unsupported/deferred pricing. Report independently invalid bounds and unknown IDs. Never sample ranges, expand alternatives, infer base prices or choose an endpoint.
- Skip/report explicit enchantment rules, selection groups, dyed equipment, effect data, explorer maps, unsupported annotations, placeholders and unknown IDs. Random enchanting requires an explicit supported type. Registered ordinary items such as `white_wool`, concrete boat IDs and `enchanted_golden_apple` remain supported.
- Treat the dye pair pack and both multiple-output fisherman cooking trades as anomalies; do not reverse them or invent workarounds.
- Collect every independently detectable issue before skipping a populated row. Row issues do not abort generation.

### Definitions, reports and file safety

- Write one nonempty profession file with a fully namespaced profession and all five ordered tier arrays: `novice`, `apprentice`, `journeyman`, `expert`, `master`, including empty tiers.
- For ordinary trades, use `villagertradingplus:buy_item` with `buy` and `reward` for one input, or `villagertradingplus:multi_input` with ordered `input_a`, `input_b` and `sell` for two inputs. Explicit enchanted types use the native definitions below.
- Use stack fields `item` and `count`; explicitly emit `max_uses`, `villager_experience` and `price_multiplier` on every trade. Infer no currency rules and emit no CVT fields.
- Write directly into the existing datapack's final profession directory. Create no separate datapack, staging package, ZIP, `pack.mcmeta` or `generated` folder.
- Keep `skipped_rows.csv` and readable `summary.txt` directly in the report directory. Diagnostics include logical CSV row number, profession, level, field, original value, reason code and explanation. A quoted multiline cell is one logical record.
- Make JSON and reports deterministic. The summary records counts, profession/issue totals, input paths, source contract, both destinations and generated basenames under `vtp-v1` ownership.
- Preflight dependencies, CSV structure, output collisions, ownership and path safety before mutation. Reject unsafe paths, links/junctions and input/output collisions.
- Replace/delete only recorded generator-owned files; preserve unrelated files and backups. Use sibling temporary files, transactional replacement and rollback across JSON/report directories, committing the summary last. Retain actionable recovery backups if restoration fails.
- Perform no automatic CVT schema/layout migration. Recognized legacy reports require manual archiving or another report directory. Preserve existing `.cvt_v1.bak` files and old CVT configs until the user removes them.
- Give actionable dependency/output errors without tracebacks. Return 0 for completed processing, including skips; 1 for fatal failures; 2 for argument errors.
- Leave mod configuration manual, including `trade_offers_per_level` (default two). Do not modify it.

## Published CSV updater contract

- Script: `scripts/update_villager_trades_csv.py`, Python 3.10+, standard library only. Download-only dependencies are network access to the published HTTPS CSV and a writable destination. No Google credentials, OAuth or third-party packages.
- Declare `DEFAULT_URL` inside the updater for the published Google Sheets tab `gid=1491219249`, whose full URL is recorded in the script and README. Keep `--url` as an optional override; follow redirects with a 30-second network timeout.
- Use `--dest` for the local snapshot, defaulting to repository `docs/trade/custom_trades.csv`. Defaults are repository-anchored; explicit relative paths use the working directory.
- Download only unless `--generate` is supplied. Invoke the sibling generator with the same interpreter and its existing `--csv` argument, using the paths declared inside the generator. Provide no registry/output/report path flags in the updater.
- Before writing, check UTF-8/BOM, strict CSV quoting, unique trimmed headers, the eight required columns and at least one populated trade row. Reject HTML/error exports. Leave individual trade issues and inconsistent record widths to generator diagnostics; preserve downloaded bytes exactly. Match the generator's five-field scaffold detection, excluding `type`.
- Before replacing changed bytes, atomically save and verify the previous snapshot as `DEST.bak`. Keep one rolling backup; create none on first download. Unchanged bytes leave CSV/backup untouched but still allow requested generation. Ignore `docs/trade/*.csv.bak` in Git.
- Use sibling temporary files and atomic replacement. Reject destination/backup links, junctions, incorrect file types and collisions with scripts/registry.
- Download, validation or backup failure leaves the current CSV in place and prevents generation. A failed final CSV replacement retains the prior CSV and verified backup. Never fall back to generation from an older snapshot after a failed download.
- Generation failure retains the downloaded CSV and backup, reports partial success and delegates generated-output rollback to the generator.
- Use friendly errors without tracebacks, exit 1 for updater failures, 2 for argument errors and propagate a completed generator's nonzero exit status. Keep standalone generation available offline.

## V2 specification and future milestone requirements

### V2: enchantments and native pricing

Select enchantments and their corresponding emerald costs together through supported native behavior. CSV ranges can describe possible vanilla prices; they must not become independent random quantities. Distinguish native enchantment-dependent costs from ordinary demand/reputation adjustments.

Limit V2 to VTP's native random equipment and book trade types. Equipment uses the shared on-traded-equipment enchantment pool and built-in enchanting-power roll; books use the shared tradeable enchantment pool and each selected enchantment's native level bounds. Do not add fixed levels, explicit enchantments, custom pools or per-trade restrictions in V2.

Require `type=sell_enchanted_book` for native random books. Read only a currency item ID from `buy`, defaulting an omitted namespace to `minecraft:`. Require exact registry membership and reject air, quantities, ranges, multiple inputs and annotations; supply no fallback currency. Ignore `reward` entirely. Emit `currency` with only an `item` field; VTP produces one randomly enchanted book, requires one plain book and determines the currency cost at runtime. Validate the implicit book and enchanted-book IDs against the registry. Specify no enchantment level or fixed book price in the CSV.

Use `type=sell_enchanted_tool` for randomly enchanted equipment, with the actual equipment ID in `reward`. Interpret the single fixed-count `buy` stack as VTP's `basePriceIn`; emit the single `reward` stack as `sell`. Add no separate base-price column. Skip/report missing costs, ranges, unknown IDs, annotations and multiple stacks. Preserve positive counts without stack-limit inference. Trust VTP to determine enchantability, including for registered unsuitable or modded items; require no eligibility allowlist or additional metadata export.

Accept either enchanted type with or without the `villagertradingplus:` prefix and emit fully namespaced JSON. Skip/report other nonempty types. Leave `type` empty for ordinary trades and infer no enchanted behavior from `reward`; do not repair `enchanted_*` IDs. Preserve common profession/tier/numeric validation, uses, XP and price multipliers, order, duplicates and all independently detectable diagnostics. A type value alone remains an empty scaffold; ignored book rewards receive no item diagnostics, but malformed CSV widths still do.

Keep Python 3.10+ and standard-library-only execution. Emit deterministic rules and leave all random rolls to VTP. Generator version is `2.0`; retain `vtp-v1` as the ownership-format identifier so valid existing reports regenerate without migration. Preserve existing CLI/path declarations and output safety. Keep the common `buy`/`reward` representation and necessary trade-specific transformations without redundant columns or arbitrary header renaming.

### V3: item variants

Define explicit groups and selection/weighting rules for boats, colored variants, dyed equipment and banner-pattern items. Distinguish concrete registered IDs from selection syntax. Decide which variants are eligible and how custom dye data is represented.

### V4: effects

Proposed syntax, subject to design approval and not accepted in V1:

```text
3 suspicious_stew (effect=night_vision;duration=100t)
```

Use explicit tick durations or an approved vanilla-duration table rather than silently inheriting a mod default. The vanilla 1.21.1 suspicious-stew durations to account for are:

| Effect ID (minecraft namespace) | Ticks | Seconds |
| --- | ---: | ---: |
| night_vision | 100 | 5 |
| jump_boost | 160 | 8 |
| weakness | 140 | 7 |
| blindness | 120 | 6 |
| poison | 280 | 14 |
| saturation | 7 | 0.35 |

Finalize supported effects, potion/arrow types, duration/amplifier syntax, validation and randomization before implementation.

### V5: explorer maps

Confirm the backend can generate destination-bearing maps, then define destinations, selection rules and required item data. Do not emit ordinary filled maps as substitutes.

## Acceptance criteria and remaining validation

- Cover defaults, BOM/reordered headers, exact registry validation, all four trade shapes, tier placement, empty tiers, duplicates, ordering and preserved quantities, including five rabbit stews.
- Cover enchanted type selection/namespaces, equipment costs, trusted runtime eligibility, book currency-only grammar, ignored rewards, implicit registry IDs and no reward-based inference.
- Cover numeric boundaries, partial records, malformed quantities, both range separators, deferred features, multiple outputs and multiple diagnostics per row.
- Cover missing/unreadable/invalid dependencies, absent default registry, actionable errors, correct exit codes, no tracebacks and unchanged outputs after fatal failures.
- Verify parseable deterministic JSON, registered emitted IDs, accurate logical row numbers and report accounting. Use fixed fixtures for behavior and accounting/schema checks for the editable workshop CSV rather than fixed live-data totals.
- Cover stale-owned-file removal, unrelated-file preservation, ownership/path rejection and rollback after failures in either destination.
- Cover updater download/validation failures, exact-byte backup rotation, unchanged snapshots, write failures, CLI behavior and real-generator integration. End-to-end verification uses configured paths without asserting particular locations and mocks downloads with the current local CSV bytes to preserve the supplied export; isolate destructive failure fixtures.
- Remaining runtime acceptance: load the existing datapack in the target VillagersTradingPlus/NeoForge instance, make actual purchases and verify KubeJS-adjusted stack behavior.
