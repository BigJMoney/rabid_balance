# Custom trades project plan

**Project status: Complete.** All five milestones are delivered. There are no outstanding implementation milestones in the agreed project scope.

## Scope and document purpose

Generate VillagersTradingPlus trade definitions from the workshop CSV and maintain a local snapshot of the published Google Sheets tab. Target **VillagersTradingPlus 1.1.1 for NeoForge / Minecraft 1.21.1**, using source commit [`eb1913f721dd9c0b7f349098d71f342ed164d6f8`](https://github.com/finallion/VillagersTradingPlus/tree/eb1913f721dd9c0b7f349098d71f342ed164d6f8) as the format contract.

This document records the completed scope and retained specification. Keep execution logs, command transcripts, test-run totals, implementation history and superseded designs out of it. [README.md](README.md) covers usage and dependencies; generated reports describe individual generation runs.

Any future enhancements require a separate request and an agreed design; they are not outstanding work for this project.

## Completed milestones

| Version | Status | Delivered capability |
| --- | --- | --- |
| V1 | Complete | Ordinary fixed-count trades, CSV updater, validation, reports and safe regeneration. |
| V2 | Complete | Randomly enchanted equipment and books with native pricing. |
| V3 | Complete | Generic tagged item trades and random dyed equipment, covering boats, colored variants and banner-pattern items. |
| V4 | Complete | Reward-component shorthand, suspicious stews, native random potions/tipped arrows and ordinary ominous-bottle trades. |
| V5 | Complete | Native explorer-map trades through a configurable destination lookup. |

Dedicated explicit-enchantment rules, custom book pools, per-trade enchantment restrictions, modded professions, randomly decorated banners, input-component syntax and alternative runtime trade backends remain outside the completed scope. Generic reward components are supported without semantic validation. Banner-pattern selection means selling a randomly chosen pattern item.

## Shared generator and ordinary-trade contract

### Inputs and interface

- Use Python 3.10+ and the standard library only. Required inputs are a UTF-8/BOM CSV and a nonempty JSON list of lowercase namespaced item IDs. Tagged/random-dyed processing additionally requires the item-to-tags export; explicit map processing requires the sell-map lookup. Generation requires no network, Minecraft installation, Java, source checkout or stack-limit export.
- Script: `scripts/generate_villager_trades.py`. Require `--csv`; declare `ITEM_IDS_PATH`, `ITEM_TAGS_PATH`, `SELL_MAP_CONFIG_PATH`, `OUTPUT_DIR` and `REPORT_DIR` inside the generator. Provide no dependency/output/report path flags or `--max-trades` option.
- Configured registry: `docs/loot_docs/minecraft_item_ids.json`. Final JSON directory: `sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades/`. Report directory: `docs/trade/`. Change these through the generator's declarations.
- Anchor configured project paths to the repository containing the script. Resolve a relative CSV argument against the working directory.
- Require headers `profession,trade_level,buy,reward,type,max_uses,villager_experience,price_multiplier,reward components`. Support reordered headers and surrounding header whitespace; reject missing or duplicate headers. Ignore extra columns, including `Completed`; support no legacy aliases.
- Preserve the CSV during generation. Corrections belong in the source sheet or a user-requested CSV edit, never inferred substitutions.

### Trade parsing and validation

- For empty-type ordinary trades, interpret `buy` as what the player gives and `reward` as what the villager gives. Accept `[positive integer] item_id`, defaulting quantity to one and namespace to `minecraft:`. Enchanted types use the field meanings specified below.
- Require exact registry membership for actual items and reject air. Explicit map rewards instead reference lookup keys. Never repair item names or infer another namespace.
- Support the 13 vanilla trading professions and levels 1–5. Quantities and uses must be positive Java 32-bit integers; XP must be a nonnegative Java 32-bit integer; price multipliers must be finite, nonnegative and within Java float bounds.
- Preserve quantities without enforcing vanilla stack limits. Emit supplied reward components without inventing metadata or defaults. The installed pack and KubeJS determine effective limits.
- Permit at most two inputs separated by `+`, in source order, and one output. Preserve duplicate trades and source order within each tier.
- Ignore blank records and scaffolds with empty `buy`, `reward`, `max_uses`, `villager_experience`, `price_multiplier` and `reward components`. A type alone remains scaffolding. Diagnose short/long records and incomplete populated rows.
- Recognize hyphen/en-dash ranges, including equal-bound ranges, and report them as unsupported/deferred pricing. Report independently invalid bounds and unknown IDs. Never sample ranges, expand alternatives, infer base prices or choose an endpoint.
- Skip/report unsupported dedicated enchantment rules, annotation-based selection groups, dyed-item shorthand, unsupported annotations, placeholders and unknown IDs. Metadata-bearing rewards need supplied components or an applicable native type. Native enchanting, dyeing, random potions and explorer maps require explicit supported types; tagged selection uses the V3 syntax below. Registered ordinary items such as `white_wool`, concrete boat IDs, `enchanted_golden_apple` and `ominous_bottle` remain supported.
- Skip unsupported selection annotations and multiple-output anomalies without reversing trades or inventing workarounds.
- Collect every independently detectable issue before skipping a populated row. Row issues do not abort generation.

### Definitions, reports and file safety

- Write one nonempty profession file with a fully namespaced profession and all five ordered tier arrays: `novice`, `apprentice`, `journeyman`, `expert`, `master`, including empty tiers.
- For ordinary trades, use `villagertradingplus:buy_item` with `buy` and `reward` for one input, or `villagertradingplus:multi_input` with ordered `input_a`, `input_b` and `sell` for two inputs. Explicit native types use the definitions below.
- Use concrete stack fields `item` and `count`, or `tag` and `count` for tagged stacks; native-book currency uses only `item`. Explicitly emit `max_uses`, `villager_experience` and `price_multiplier` on every trade. Emit no CVT fields.
- Write directly into the existing datapack's final profession directory. Create no separate datapack, staging package, ZIP, `pack.mcmeta` or `generated` folder.
- Keep `skipped_rows.csv` and readable `summary.txt` directly in the report directory. Diagnostics include logical CSV row number, profession, level, field, original value, reason code and explanation. A quoted multiline cell is one logical record.
- Make JSON and reports deterministic. The summary records counts, profession/issue totals, input paths including conditional dependencies when loaded, source contract, both destinations and generated basenames under `vtp-v1` ownership. Generator version is `5.0`.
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
- Before writing, check UTF-8/BOM, strict CSV quoting, unique trimmed headers, the nine required columns and at least one populated trade row. Reject HTML/error exports. Leave individual trade issues and inconsistent record widths to generator diagnostics; preserve downloaded bytes exactly. Match the generator's six-field scaffold detection, excluding `type`.
- Before replacing changed bytes, atomically save and verify the previous snapshot as `DEST.bak`. Keep one rolling backup; create none on first download. Unchanged bytes leave CSV/backup untouched but still allow requested generation. Ignore `docs/trade/*.csv.bak` in Git.
- Use sibling temporary files and atomic replacement. Reject destination/backup links, junctions, incorrect file types and collisions with scripts, item registry, configured tag export or sell-map lookup, even when conditional dependencies are not loaded.
- Download, validation or backup failure leaves the current CSV in place and prevents generation. A failed final CSV replacement retains the prior CSV and verified backup. Never fall back to generation from an older snapshot after a failed download.
- Generation failure retains the downloaded CSV and backup, reports partial success and delegates generated-output rollback to the generator.
- Use friendly errors without tracebacks, exit 1 for updater failures, 2 for argument errors and propagate a completed generator's nonzero exit status. Keep standalone generation available offline.

## Completed milestone specifications

### V2: enchantments and native pricing

Select enchantments and their corresponding emerald costs together through supported native behavior. CSV ranges can describe possible vanilla prices; they must not become independent random quantities. Distinguish native enchantment-dependent costs from ordinary demand/reputation adjustments.

Limit V2 to VTP's native random equipment and book trade types. Equipment uses the shared on-traded-equipment enchantment pool and built-in enchanting-power roll; books use the shared tradeable enchantment pool and each selected enchantment's native level bounds. Do not add fixed levels, explicit enchantments, custom pools or per-trade restrictions in V2.

Require `type=sell_enchanted_book` for native random books. Read only a currency item ID from `buy`, defaulting an omitted namespace to `minecraft:`. Require exact registry membership and reject air, quantities, ranges, multiple inputs and annotations; supply no fallback currency. Ignore `reward` entirely. Emit `currency` with only an `item` field; VTP produces one randomly enchanted book, requires one plain book and determines the currency cost at runtime. Validate the implicit book and enchanted-book IDs against the registry. Specify no enchantment level or fixed book price in the CSV.

Use `type=sell_enchanted_tool` for randomly enchanted equipment, with the actual equipment ID in `reward`. Interpret the single fixed-count `buy` stack as VTP's `basePriceIn`; emit the single `reward` stack as `sell`. Add no separate base-price column. Skip/report missing costs, ranges, unknown IDs, annotations and multiple stacks. Preserve positive counts without stack-limit inference. Trust VTP to determine enchantability, including for registered unsuitable or modded items; require no eligibility allowlist or additional metadata export.

Accept either enchanted type with or without the `villagertradingplus:` prefix and emit fully namespaced JSON. Skip/report other nonempty types. Leave `type` empty for ordinary trades and infer no enchanted behavior from `reward`; do not repair `enchanted_*` IDs. Preserve common profession/tier/numeric validation, uses, XP and price multipliers, order, duplicates and all independently detectable diagnostics. A type value alone remains an empty scaffold; ignored book rewards receive no item diagnostics, but malformed CSV widths still do.

Keep Python 3.10+ and standard-library-only execution. Emit deterministic rules and leave all random rolls to VTP. Retain `vtp-v1` as the ownership-format identifier so valid existing reports regenerate without migration. Preserve existing CLI/path declarations and output safety. Keep the common `buy`/`reward` representation and necessary trade-specific transformations without redundant columns or arbitrary header renaming.

### V3: item variants

Support generic `[quantity] #tag_id` item-tag expressions in the common `buy`/`reward` CSV fields, defaulting quantity to one and namespace to `minecraft:`. For empty-type rows, infer `buy_tagged_item` when the buy stack is tagged, retaining `buy`/`reward`; infer `sell_tagged_item` when the reward stack is tagged, mapping `buy` to `priceIn` and `reward` to `sell`. Emit `tag` without the CSV's `#` and preserve its fixed `count`. Concrete item trades retain their existing behavior.

Require one input/output stack and exactly one tagged side. Skip/report two-sided tags, tagged multiple-input trades, multiple outputs, ranges and annotations. Infer tags only for empty-type rows; tags cannot override explicit enchanted/dyed types. Preserve ignored V2 book rewards. Retain all independently detectable row diagnostics.

These native types choose one tag member uniformly when an offer is generated; tagged inputs do not accept arbitrary members interchangeably on each purchase. Python performs no random selection or quantity clamping. Document VTP's tagged-count cap of 64 and the selected member's effective stack limit. The user supplies the boat quantity as one; never rewrite it automatically.

Use tags for boat selection, colored item variants and banner-pattern items rather than hardcoded variant groups. The NeoForge item tag `c:loom_patterns` is suitable for banner-pattern item selection; banner-pattern registry tags are a different registry and cannot be used as item tags. Keep randomly decorated banners outside scope.

Use explicit `type=sell_dyed_armor` (also accepting the VTP namespace) for native random dyeing, with one concrete cost stack in `buy` and one actual dyeable item stack in `reward`. Map `buy` to `priceIn` and `reward` to `sell`; preserve counts and common trade settings. Validate the reward's `minecraft:dyeable` membership using the export. Let VTP perform native dye blending. Add no dedicated fixed-color or dye/enchantment combination syntax; manually supplied reward components follow the V4 passthrough contract. Never repair item names.

Declare `ITEM_TAGS_PATH` inside the generator, defaulting to `docs/loot_docs/item_tags_by_item-with_loot_tags.json`, with no CLI flag. Load it once only when processing tagged or random-dyed trades; ordinary/V2-only runs, type-only scaffolds and ignored book rewards do not require it. Accept a nonempty UTF-8/BOM JSON object mapping namespaced item IDs to lists of namespaced item-tag IDs; allow empty lists and deduplicate memberships. Missing/unreadable/malformed/incorrectly structured dependencies fail with actionable errors before output mutation and without tracebacks.

Validate each referenced tag against the reverse membership index. Skip/report unknown/empty tags and any referenced member that is air, absent from the item registry or requires deferred metadata. Reject the whole trade rather than filtering members or rewriting tags. Do not reject the entire snapshot for unrelated item-registry differences. Validation reflects the supplied export; installed runtime tags must match it. Native enchantment eligibility remains delegated to VTP.

Retain the `vtp-v1` ownership format and existing CLI, destination, cleanup, rollback and backup behavior. Record the tag-export path in the summary when loaded. Protect its configured path from generator output collisions and updater destination/backup collisions, including when it is not loaded.

### V4: effects

- Use the dedicated `reward components` column exclusively for the item the player receives, regardless of the trade's direction or native output-field name. Add no input-component syntax.
- Accept comma-separated `key=value` shorthand, recursive `{key=value}` objects and `[...]` lists, without top-level braces or parentheses. Support bare strings, double-quoted strings with JSON escapes, finite JSON numbers, booleans and null. Quote strings containing whitespace or structural delimiters, or to preserve numeric/boolean-looking values as strings. Namespaced identifiers need no quotes.
- Convert shorthand to the output stack's `components` object. Reject malformed syntax and duplicate keys. Preserve supplied names and values; do not add namespaces, durations, amplifiers or defaults. Perform no semantic validation of component names, effect IDs, field types, bounds or item compatibility.
- Route components to `reward` for `buy_item` / `buy_tagged_item`, and to `sell` for `multi_input` / `sell_tagged_item` / `sell_enchanted_tool` / `sell_dyed_armor`. Skip/report nonempty component cells for native books, potions and maps because those factories construct their outputs.
- A supplied patch permits registered metadata-bearing rewards, including tagged reward members, without filtering members or checking patch compatibility. Registry, air, quantity and trade-structure validation still apply. Generic component syntax adds no automatic semantic helpers.
- Suspicious stews use ordinary trades with real item IDs and explicit reward components, for example `suspicious_stew_effects=[{id=night_vision, duration=100}]`. Missing durations are not generator errors when the shorthand parses. Old inline item annotations remain unsupported.
- Native `sell_potion`, accepting the VTP namespace prefix, requires two concrete inputs in `priceIn + convertible` order and one concrete reward mapped to `sell`. Preserve independent counts and common settings; infer no conversion ratios. VTP selects a brewable potion with effects at offer creation. Potion-bottle conversion inputs require water variants at runtime.
- Ominous bottles are ordinary items. A cleric purchase with no component restrictions accepts all amplifier levels for the same fixed payment. Add no level-dependent matching or dynamic rewards.
- Player-crafted weak potions remain a separate pack feature. Add no minor-only random potion pool, duration-scaling helper or additional effect/potion registry dependency.

### V5: explorer maps

- Activate map generation only through `sell_map`, also accepting the VTP namespace prefix. Add no map-specific CSV columns.
- Require two concrete inputs in `priceIn + buy` order; an empty map (`minecraft:map`) can replace the vanilla compass. Preserve input counts and validate actual item IDs normally.
- Interpret the reward identifier as a map-config lookup key rather than an item-registry entry, defaulting omitted CSV namespaces to `minecraft:`. Require exactly one reward with omitted quantity or count one. Reject tags, ranges, annotations, multiple outputs and nonempty reward components. Validate the implicit `minecraft:filled_map` output against the item registry.
- Declare `SELL_MAP_CONFIG_PATH` inside the generator, defaulting to `configs/trade_sell_map.json`, with no CLI override. Load once only for attempted populated map trades; other trades and type-only scaffolds do not require it.
- Require a nonempty UTF-8/BOM JSON array with exactly four string fields per entry: `item`, `structure_id`, `name`, `decoration`. Lookup keys must be unique lowercase fully namespaced identifiers. Destination and decoration IDs default omitted namespaces to `minecraft:`; destination tags have no `#`. An empty name retains the default map title.
- Validate the entire config's JSON/schema and identifier syntax, including unused entries and duplicate keys. Do not resolve destination tags, decorations or translation keys. Missing/unreadable/invalid required configs fail before output mutation with actionable errors; unknown per-row lookup keys are skipped/reported.
- Emit native `sell_map` definitions with `priceIn`, `buy`, `structure_id`, `name`, `decoration` and the common settings. Emit no lookup `item`, `reward`, `sell` or output-count field.
- Record the lookup path in the summary when loaded; protect it from generator output and updater destination/backup collisions even when not loaded. Preserve transactional output ownership and rollback.
- Delegate world searches and map creation to VTP. The pinned factory uses radius parameter 100, skips already-located structures, creates scale-2 maps and omits an offer when no destination is found. Repeated purchases retain the selected map. Add no alternate backend, configurable searches, ordinary filled-map substitutes or automatic icon registration/remapping.

## Retained validation requirements

- Cover defaults, BOM/reordered headers, exact registry validation, all nine trade shapes, tier placement, empty tiers, duplicates, ordering and preserved quantities, including five rabbit stews.
- Cover enchanted type selection/namespaces, equipment costs, trusted runtime eligibility, book currency-only grammar, ignored rewards, implicit registry IDs and no reward-based inference.
- Cover tagged syntax, defaults, membership validation, invalid members, two-sided/multiple-input rejection, explicit-type conflicts, dyeability, conditional dependency loading, snapshot structure and protected tag-export paths.
- Cover recursive component syntax, syntax-only validation, output routing, native factory conflicts, stew data, ordinary ominous bottles and native potion conversion trades.
- Cover all supplied map presets, lookup-only reward keys, implicit outputs, config structure/duplicates, syntax-only destination validation, conditional loading, protected paths and original row diagnostics.
- Cover numeric boundaries, partial records, malformed quantities, both range separators, deferred features, multiple outputs and multiple diagnostics per row.
- Cover missing/unreadable/invalid dependencies, absent default registry, actionable errors, correct exit codes, no tracebacks and unchanged outputs after fatal failures.
- Verify parseable deterministic JSON, registered emitted IDs, accurate logical row numbers and report accounting. Use fixed fixtures for behavior and accounting/schema checks for the editable workshop CSV rather than fixed live-data totals.
- Cover stale-owned-file removal, unrelated-file preservation, ownership/path rejection and rollback after failures in either destination.
- Cover updater download/validation failures, exact-byte backup rotation, unchanged snapshots, write failures, CLI behavior and real-generator integration. End-to-end verification uses configured paths without asserting particular locations and mocks downloads with the current local CSV bytes to preserve the supplied export; isolate destructive failure fixtures.
- Keep installed-pack dependencies and runtime limitations documented in the README; individual generation results belong in reports rather than this project plan.
