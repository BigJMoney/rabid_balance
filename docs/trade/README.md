# CSV-to-CVT generator (v1)

[`generate_villager_trades.py`](../../scripts/generate_villager_trades.py) converts a workshop trade CSV into Custom Villager Trades (CVT) profession configs. Invalid and unsupported rows are skipped and reported. The input CSV is never edited.

See [PLAN.md](PLAN.md) for settled decisions, validation results, and the deferred version roadmap.

## Required external dependencies

| Dependency | Purpose and required format | Location / override |
| --- | --- | --- |
| Python 3.10 or later | Runs the generator. Check with `python --version`; install Python or use an appropriate interpreter if that command is unavailable. | Your Python installation; invoke the script with that interpreter. |
| Trade CSV | UTF-8 text, with or without a BOM, containing the header below and at least one data row. | Required `--csv PATH`; there is no implicit input file. |
| Item registry JSON | A nonempty JSON list of lowercase, namespaced item ID strings exported from the target modpack. Used to reject unknown names. Include both vanilla and modded items. | Defaults to `docs/loot_docs/minecraft_item_ids.json`; override with `--item-ids PATH`. |

**The registry JSON is required even if every trade uses vanilla items.** A snapshot is tracked in the current checkout; registry exports can be Git-ignored or absent in other checkouts or script-only distributions. Ensure the file exists rather than relying on its availability from Git. Despite its filename, the current snapshot includes modded IDs as well as `minecraft:` IDs. Refresh the export when the pack's registry changes. The generator does not obtain or rebuild this export.

Example registry contents:

```json
[
  "minecraft:coal",
  "minecraft:emerald",
  "alexsmobs:maggot"
]
```

No third-party Python packages, `pip` installs, network access, Minecraft installation, Java installation, or mod source checkout are needed to run the script. The source links below are documentation references, not runtime dependencies. A compatible CVT mod installation, its loader/dependencies, and the referenced items are needed separately to **use the generated configs in Minecraft**.

## Run

From the repository root, in PowerShell or another terminal:

```powershell
python scripts/generate_villager_trades.py --csv "docs/trade/Custom Villager Trades (1.21.1) - 3. Sorted Output.csv"
```

With explicit inputs and output location:

```powershell
python scripts/generate_villager_trades.py --csv "new_trades.csv" --item-ids "items.json" --output-dir "trade_output" --max-trades 3
```

`--item-ids` defaults to the registry snapshot listed above. `--output-dir` defaults to `docs/trade/generated`. Both defaults are anchored to the repository containing the script, independent of the terminal's working directory. Paths explicitly passed on the command line are relative to the working directory unless absolute. `--max-trades` defaults to `2` and must be a positive Java 32-bit integer.

Use `python scripts/generate_villager_trades.py --help` for the command-line reference.

## CSV contract

Required header (column order may vary):

```csv
profession,tradeLevel,request,offer,maxUses,tradeExp,priceMultiplier
```

`Completed` and other extra columns are ignored. Surrounding header whitespace is trimmed; header names otherwise match exactly and must be unique. Rows with empty `request`, `offer`, `maxUses`, `tradeExp`, and `priceMultiplier` are ignored as scaffolds, even if profession, level, or checkbox fields are populated. Physically blank records are ignored too. A short or overlong record is reported rather than treated as a scaffold.

Item syntax:

| Cell | Meaning |
| --- | --- |
| `coal` | One `minecraft:coal`. |
| `8 coal` | Eight `minecraft:coal`. |
| `8 minecraft:coal` | Same, with an explicit namespace. |
| `1 alexsmobs:maggot` | One registered modded item; its namespace must be provided. |
| `17-34 emerald` | An inclusive random quantity from 17 through 34. |
| `8–22 emerald` | Same range syntax using an en dash. |
| `1 emerald + 5 bowl` | Two input stacks, allowed only in `request`. |

Whitespace around range dashes is accepted. Equal range bounds become a fixed quantity. Quantities must be positive Java 32-bit integers and range maxima must not be below minima. IDs are case-sensitive lowercase registry IDs. Missing namespaces become `minecraft:`; no aliases, typo corrections, or other namespace inference are applied. For example, `raw_cod` and `empty_map` are reported as unknown `minecraft:raw_cod` and `minecraft:empty_map`.

Only the 13 vanilla trading professions are supported: armorer, butcher, cartographer, cleric, farmer, fisherman, fletcher, leatherworker, librarian, mason, shepherd, toolsmith, and weaponsmith. Their `minecraft:` namespace is optional. Levels must be integers from 1 through 5. `maxUses` must be positive; `tradeExp` must be nonnegative; both must fit a Java 32-bit integer. `priceMultiplier` must be finite, nonnegative, and representable by a Java float. Values are preserved rather than rebalanced.

Trades retain source order and duplicates within each profession. One output stack is supported; multiple different outputs cannot be combined using `+`. All independently detectable problems on a populated row are reported before the entire row is skipped.

## Deferred and malformed entries

V1 skips and reports:

- Unknown registry IDs, malformed quantities, placeholders such as `?` and `? alexsmobs:maggot`, incomplete fields, and invalid numeric values.
- Enchanted gear shorthand and enchanted books requiring enchantment rules.
- Suspicious stews, potions, tipped arrows, and filled maps requiring item data.
- Boat alternatives, `(any_color)`, `(all_colors)`, banner alternatives, other annotations, and dyed gear shorthand.
- Explorer maps, dye pair packs, more than two inputs, and multiple outputs, including the original fisherman cooking trades.

Explicit registered color items such as `white_wool` and `black_dye` are ordinary items. An ordinary registered item with “enchanted” in its name, such as `enchanted_golden_apple`, is also allowed. Deferred entries are never silently converted into plain gear, effectless stews, or unfinished maps.

## Outputs and installation

```text
generated/
  custom villager trades/
    armorer.json
    ...one file per profession with valid trades...
  skipped_rows.csv
  summary.txt
```

Each profession config sets `removeOtherTrades: true` and the selected `maxTrades`. The generated entries form the available trade pool; CVT normally chooses two per level rather than giving every pool entry to every villager. Professions without valid trades do not get an empty config.

`skipped_rows.csv` is UTF-8 with a BOM for spreadsheet compatibility. Its columns are `csv_row`, `profession`, `trade_level`, `field`, `original_value`, `reason_code`, and `explanation`. `csv_row` is the logical CSV/spreadsheet row number, with the header as row 1; a quoted multiline cell still belongs to one record. A skipped trade may produce several diagnostic rows.

`summary.txt` is a UTF-8 plain-text report using `label: value` lines and indented sections, following the style of `docs/loot_docs/resolved_loot_v10_report.txt`. It contains input paths, source/version information, generated/skipped/ignored counts, issue counts, profession counts, and the owned output filenames. Count sections are sorted by descending count, then name. It has no timestamp, so unchanged inputs and settings produce identical file contents. For example:

```text
generator: generate_villager_trades
generator version: 1.0
...
total rows: 325
generated trades: 129
skipped rows: 96
ignored rows: 100
professions: 13
diagnostics: 159

trades by profession:
  minecraft:armorer: 23
  ...

issues by code:
  unknown_item: 70
  ...

generated files:
  custom villager trades/armorer.json
  ...
  skipped_rows.csv
  summary.txt
```

Row accounting is:

```text
input_rows = generated_trades + skipped_rows + ignored_rows
```

Reruns replace previously recorded generated files and remove stale generated profession configs. Unrelated files are preserved. The generator marker at the top of `summary.txt` and the final `generated files:` section record output ownership; keep them intact and keep the summary with its outputs. If a new output filename already exists without ownership recorded in the summary, the script stops instead of overwriting it. Use a dedicated output directory. Links, junctions, unsafe ownership filenames, and collisions with input files are rejected.

Existing outputs from the JSON-summary version migrate automatically: if `summary.txt` is absent, the generator validates ownership from `summary.json`, generates the text report, and removes the old owned JSON summary after staging the new outputs. Failed replacements restore the old output files. Subsequent runs use `summary.txt`; unrelated JSON files are preserved.

Copy only the profession JSON files into the game's `config/custom villager trades/` directory for the target CVT installation. Keep the summary and reports outside that live config directory. Test new villagers and inspect the game log; existing villagers may retain stored trades. Offline validation checks the supplied registry and the inspected source format; in-game loading and item behavior have not been verified here.

## Errors and recovery

The script checks required inputs and the full CSV before creating or replacing output files. Missing, unreadable, empty, malformed, or incorrectly structured dependencies produce an actionable `Error:` message and exit status `1`, without a Python traceback. Missing arguments and invalid command-line values use argparse's friendly usage errors (exit status `2`).

For example, a missing registry reports its exact path, explains that it is missing, and directs you to supply an export using `--item-ids PATH`. Expected file-access and output errors identify the path and suggest checking permissions or selecting another directory.

| Problem | Action |
| --- | --- |
| Missing item registry | Supply a target-pack item ID export with `--item-ids`; do not replace it with an empty list. |
| Registry contains an object, short names, or non-string entries | Export a nonempty JSON list of full IDs as shown above. |
| Unknown item reported in the CSV | Correct the source export, or refresh a stale registry snapshot. No automatic renaming occurs. |
| Missing/duplicate CSV headers or broken quoting | Fix or re-export the CSV and rerun. Existing output files are unchanged. |
| Output is unowned, or the ownership summary is invalid | Preserve those files and choose a fresh `--output-dir`, or restore the generator's original summary. |
| File is open, access is denied, or the disk is full | Close the file, check permissions/free space, or select another output directory. |

Successfully processing a CSV returns `0`, including runs that skip some or all trades. Review the summary and report to distinguish a complete trade pool from a partial one. Output files are staged and backed up before replacement; ordinary write failures roll back changed files. If restoration itself fails, the friendly error identifies the retained backup directory for manual recovery.

## Source of truth: amountRange

This generator targets the inspected 1.21.1 CVT source at commit [`5e4668190fef4477332045607cc675404157d083`](https://github.com/DraconicArcher/CustomVillagerTrades/tree/5e4668190fef4477332045607cc675404157d083). In [`TradeItem.getAmount()`](https://github.com/DraconicArcher/CustomVillagerTrades/blob/5e4668190fef4477332045607cc675404157d083/src/main/java/uk/co/dotcode/customvillagertrades/trades/TradeItem.java), the implementation is:

```java
return amount + RANDOM.nextInt(amountRange + 1);
```

Thus `amountRange` is an **inclusive offset**, not an absolute maximum. The readable range `17-34 emerald` becomes:

```json
{"itemKey": "minecraft:emerald", "amount": 17, "amountRange": 17}
```

The [wiki](https://www.spacecatcode.co.uk/pages/wiki/CVT/trade-item-object.html) describes an exclusive absolute upper bound instead. V1 deliberately follows the pinned source, as requested. Recheck the source before targeting a different CVT build. See also the source's [`MyTradeConverted`](https://github.com/DraconicArcher/CustomVillagerTrades/blob/5e4668190fef4477332045607cc675404157d083/src/main/java/uk/co/dotcode/customvillagertrades/trades/MyTradeConverted.java) and [`TradeCollection`](https://github.com/DraconicArcher/CustomVillagerTrades/blob/5e4668190fef4477332045607cc675404157d083/src/main/java/uk/co/dotcode/customvillagertrades/trades/TradeCollection.java).

## Verification

```powershell
python -m unittest discover -s scripts -p test_generate_villager_trades.py -v
```

The focused suite covers conversion, diagnostics, dependency errors, plain-text summary formatting, migration from JSON summaries, deterministic generation, output ownership, stale-file cleanup, and rollback. Its original-CSV integration case is skipped if that CSV or registry snapshot is absent; the remaining tests create their own temporary dependencies.

Verified original snapshot on 2026-12-05: **325 rows = 129 generated trades + 96 skipped trades + 100 ignored scaffolds**, with 13 profession configs and 159 individual diagnostics. In-game verification remains pending.
