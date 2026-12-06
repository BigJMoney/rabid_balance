# CSV-to-VillagersTradingPlus generator (V1)

[`generate_villager_trades.py`](../../scripts/generate_villager_trades.py) converts ordinary fixed-count trades into **VillagersTradingPlus 1.1.1 for NeoForge / Minecraft 1.21.1** profession definitions. Invalid or deferred rows are skipped and fully reported. The source CSV is never edited.

V1 was rewritten from scratch. The previous Custom Villager Trades (CVT) script, test module and reports remain as byte-verified `.cvt_v1.bak` files. See [PLAN.md](PLAN.md) for the specification, history and deferred V2–V5 roadmap.

## Required execution dependencies

| Dependency | Purpose and format | Default location and override |
| --- | --- | --- |
| Python 3.10 or later | Runs the standalone generator. Check `python --version`. | Your Python interpreter; invoke the script with it. |
| Trade CSV | UTF-8, optionally with a BOM, containing the required headers and at least one data record. | Required `--csv PATH`; no implicit CSV filename. Current input: `docs/trade/custom_trades.csv`. |
| Item registry JSON | A nonempty JSON list of lowercase namespaced item-ID strings from the target pack, including its modded items. Used to reject unknown IDs. | Repository `docs/loot_docs/minecraft_item_ids.json`; override with `--item-ids PATH`. |

Example registry: `["minecraft:coal", "minecraft:emerald", "example:coin"]`.

The registry is required even for vanilla-only trades. A snapshot is currently tracked in this checkout, but exports may be Git-ignored or missing in other distributions. Supply it separately when absent. The script does not download or rebuild registries; refresh the export when the target pack changes.

**No third-party Python packages, network access, Java, Minecraft installation or mod source checkout are required to generate files.** No stack-limit export is required in V1. The source links below are references, not execution dependencies.

Using the output separately requires a compatible VillagersTradingPlus/NeoForge 1.21.1 installation, the referenced items, and the installed datapack. Trades that depend on KubeJS item changes also require those changes in the running pack; KubeJS is not a generator dependency.

## Commands and destinations

From the repository root:

```powershell
python scripts/generate_villager_trades.py --csv docs/trade/custom_trades.csv
```

Optional overrides:

```powershell
python scripts/generate_villager_trades.py --csv trades.csv --item-ids items.json --output-dir final_trade_files --report-dir trade_reports
```

| Option | Meaning |
| --- | --- |
| `--csv` | Required CSV input. |
| `--item-ids` | Required item registry, defaulting to `docs/loot_docs/minecraft_item_ids.json`. |
| `--output-dir` | Final profession JSON directory, defaulting to `sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades/`. Overrides receive profession files directly. |
| `--report-dir` | Directory for `summary.txt` and `skipped_rows.csv`, defaulting to `docs/trade/`. |

Defaults are anchored to the repository containing the script, independently of the shell's working directory. Explicit relative paths are relative to the working directory. Run `--help` for the CLI reference.

`--max-trades` has been removed. Manage `trade_offers_per_level` in the game's `config/villagertradingplus/villagertradingplus-1.0-config.json5`; its default is **2**. The generator does not read or modify mod configuration. The mod's global price settings also apply at runtime; their neutral defaults preserve the configured starting prices.

## CSV contract

Required headers, in any order:

```csv
profession,trade_level,buy,reward,max_uses,villager_experience,price_multiplier
```

Surrounding header whitespace is trimmed; names otherwise match exactly and must be unique. Legacy camelCase headers are not aliases. `Completed` and other extra columns are ignored and do not gate generation.

`buy` is what the player gives the villager; `reward` is what the villager gives the player. Item grammar:

| Cell | Meaning |
| --- | --- |
| `coal` | One `minecraft:coal`. |
| `8 coal` | Eight `minecraft:coal`. |
| `8 minecraft:coal` | Same, explicitly namespaced. |
| `1 example:coin` | A registered item from the specified namespace. |
| `1 emerald + 5 bowl` | Two input stacks, allowed only in `buy`, preserving their order. |
| `5 rabbit_stew` | Five items, without imposing a vanilla stack limit. |

Names are case-sensitive. An omitted namespace is `minecraft:`. Every item must exist in the supplied registry; air is rejected. Names such as `raw_cod` and `empty_map` are reported, never corrected or substituted. Explicit registered colors, concrete boat IDs and ordinary items such as `enchanted_golden_apple` are supported.

- Professions are the 13 vanilla trading professions: armorer, butcher, cartographer, cleric, farmer, fisherman, fletcher, leatherworker, librarian, mason, shepherd, toolsmith and weaponsmith. The `minecraft:` namespace is optional.
- `trade_level` is an integer 1–5, mapped to novice, apprentice, journeyman, expert and master.
- Quantities and `max_uses` are positive Java 32-bit integers. `villager_experience` is a nonnegative Java 32-bit integer. `price_multiplier` is finite, nonnegative and within Java float limits.
- Source order within each tier and duplicate trades are preserved. There can be at most two input stacks and one output stack.
- Rows with empty `buy`, `reward`, `max_uses`, `villager_experience` and `price_multiplier` are ignored as scaffolds, even if profession, level or checkbox fields are populated. Blank records are also ignored. Short/long records and partially populated trades are reported.

Quantities are written as supplied, with no vanilla stack-size inference, clamping or injected item components. The installed pack's actual item definitions determine what the mod accepts. In this pack, the [KubeJS startup script](../../scripts/kubejs/startup_scripts/vanilla.js) sets bowl foods to eight; actual trade behavior remains an in-game check.

## Deferred and malformed rows

V1 skips and reports unknown IDs, placeholders, malformed quantities, invalid numbers, incomplete fields, multiple outputs and unsupported annotations. It also defers:

- Enchanted gear/book rules and native enchantment-dependent pricing.
- Boat/color/banner selection groups and dyed-gear shorthand.
- Suspicious stews, potions, tipped arrows and ominous bottles requiring effect/amplifier data.
- Filled/explorer maps requiring destinations.
- Dye pair packs and multi-output fisherman anomalies, without inventing workarounds.

Ranges such as `17-34 emerald` and `8–22 emerald` receive `unsupported_range` diagnostics. They may describe possible native prices rather than independent random quantities. V1 never samples a range, expands it into alternatives, derives a base price, or selects an endpoint. Equal-bound ranges are also deferred. Invalid bounds and unknown items are reported independently.

Every independently detectable issue is collected before the whole row is skipped. No metadata is silently discarded to emit plain gear, effectless stew or unfinished maps.

## Generated files and installation

```text
sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades/
  armorer.json
  ...one file per profession with valid trades...
docs/trade/
  skipped_rows.csv
  summary.txt
```

This is the **final location inside the existing `rabid_balance` datapack**. No additional datapack, staging package, ZIP, `pack.mcmeta` or `generated` folder is created. Install the existing datapack through the pack's normal distribution workflow.

VillagersTradingPlus loads `default_villager_trades` as replacement definitions. Its similarly named `vanilla_trades` folder contains unloaded reference templates. The namespace can remain `villagertradingplus`; the JSON's `profession` determines the target profession. A generated file replaces that profession's available pool, including empty tiers; a profession with no generated file keeps its normal pool. Existing saved offers are not rewritten.

Each definition includes all five tier arrays. Single-input rows become `villagertradingplus:buy_item` with `buy` and `reward`, including when emeralds are the input. Two-input rows become `villagertradingplus:multi_input` with `input_a`, `input_b` and `sell`. Every trade explicitly includes the three CSV settings. No CVT `removeOtherTrades`, `maxTrades`, `itemKey`, `amount` or `amountRange` fields are emitted.

## Reports, ownership and recovery

`skipped_rows.csv` is UTF-8 with a BOM. Its columns are `csv_row`, `profession`, `trade_level`, `field`, `original_value`, `reason_code` and `explanation`. Row numbers are logical CSV records with header = 1; a quoted multiline cell remains one record. Original cell text is retained. One skipped row can produce multiple diagnostics.

`summary.txt` follows the readable `label: value` and indented-section style of `resolved_loot_v10_report.txt`. It records input paths, both destinations, target/source versions, row counts, profession and issue totals, and owned filenames. Count sections sort by descending total then name. It has no timestamp, so identical inputs and options produce identical bytes.

```text
input_rows = generated_trades + skipped_rows + ignored_rows
```

The summary's `ownership format: vtp-v1`, target backend, matching directories and final `generated files:` section establish ownership. Keep it intact with the reports. Reruns replace owned outputs and remove only stale owned profession files. Unrelated files and `.cvt_v1.bak` backups are preserved. A conflicting unowned filename, invalid summary, mismatched directories, input/output collision, link or junction is rejected before output mutation.

CVT output/layout migration is deliberately absent. An active CVT text report or recognized former JSON report requires archiving the old reports or selecting a fresh report directory. The initial rewrite already archived these four files by appending `.cvt_v1.bak`:

- The old generator and `test_generate_villager_trades.py` in `scripts/`.
- The old `summary.txt` and `skipped_rows.csv` here.

Their bytes were verified before and after replacement. They remain for the user to delete after testing; backups are not automatically removed or discovered as tests. Old CVT config files, if present elsewhere, are not migrated or deleted.

Inputs and the entire CSV are checked before writes. Expected fatal failures print a concise `Error:` naming the file and corrective action, with no traceback. Missing arguments, unknown options and invalid CLI syntax return **2**; fatal input/output failures return **1**; successful processing, even with skipped rows or no generated trades, returns **0**.

| Problem | Corrective action |
| --- | --- |
| Missing/unreadable CSV or registry | Check the named path, encoding and permissions; use `--csv PATH` or `--item-ids PATH`. |
| Empty/malformed/wrongly structured registry | Supply a nonempty JSON list of lowercase namespaced IDs. |
| Missing/duplicate headers or broken quoting | Fix or re-export the input CSV; existing outputs remain unchanged. |
| Unknown items or unsupported rows | Correct the source data or defer that feature; inspect all diagnostics. |
| Legacy, invalid or mismatched ownership report | Archive legacy reports, restore the matching VTP summary, or choose a fresh `--report-dir`. |
| Unowned output conflict | Preserve the existing file and use another destination, or restore its valid ownership report. |
| Locked files, permission errors or full disk | Close the files, check permissions/free space, or choose another output/report directory. |

Temporary files beside each destination support safe replacement across drives. The summary is committed last. Ordinary commit failures restore replaced and removed files in both destinations. If restoration itself fails, the error identifies the retained `.vtp-write-*/original` backups for manual recovery. The generator never cleans unrelated datapack directories.

## Source contract and verification

Target: [VillagersTradingPlus 1.1.1 / NeoForge 1.21.1](https://modrinth.com/mod/villagerstradingplus/version/1.1.1%2Bmc1.21.1-neoforge), source commit [`eb1913f721dd9c0b7f349098d71f342ed164d6f8`](https://github.com/finallion/VillagersTradingPlus/tree/eb1913f721dd9c0b7f349098d71f342ed164d6f8). The pinned source controls the generated field names and loader path. The former CVT `amountRange` wiki discrepancy is retained as historical research in [PLAN.md](PLAN.md), and does not apply to VTP output.

Run:

```powershell
python -m unittest discover -s scripts -p test_generate_villager_trades.py -v
```

Verified on 2026-12-06: **30 tests run; 29 passed; one real-symlink test skipped because this Windows host cannot create links.** Simulated Windows reparse-point rejection passed. Tests cover dependencies, conversion, diagnostics, ownership, deterministic regeneration and rollback, including recovery when rollback itself fails.

Current CSV/4,532-ID registry baseline: **323 rows = 129 generated + 94 skipped + 100 ignored**, across **13 professions**, with **127 one-input trades, two two-input trades and 168 diagnostics**. The diagnostic increase from the CVT reference's 155 is exactly the 13 newly explicit range diagnostics; accepted/skipped populated-row counts are unchanged.

Verified parseable generated JSON, registered output IDs, accurate report rows, deterministic reruns, unchanged CSV/registry/pack metadata and intact backups. In-game loading, actual purchases and KubeJS-adjusted stack behavior remain **pending**.
