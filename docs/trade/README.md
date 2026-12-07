# CSV-to-VillagersTradingPlus generator (V2)

[`generate_villager_trades.py`](../../scripts/generate_villager_trades.py) converts ordinary fixed-count trades and native random enchanted equipment/book trades into **VillagersTradingPlus 1.1.1 for NeoForge / Minecraft 1.21.1** profession definitions. Invalid or deferred rows are skipped and fully reported. The source CSV is never edited.

Existing `.cvt_v1.bak` files remain outside generator ownership for the user to remove. See [PLAN.md](PLAN.md) for the current specification and deferred V3–V5 roadmap.

## Required execution dependencies

| Dependency | Purpose and format | Configured location or input option |
| --- | --- | --- |
| Python 3.10 or later | Runs the standalone generator. Check `python --version`. | Your Python interpreter; invoke the script with it. |
| Trade CSV | UTF-8, optionally with a BOM, containing the required headers and at least one data record. | Required `--csv PATH`; no implicit CSV filename. Current input: `docs/trade/custom_trades.csv`. |
| Item registry JSON | A nonempty JSON list of lowercase namespaced item-ID strings from the target pack, including its modded items. Used to reject unknown IDs. | Repository `docs/loot_docs/minecraft_item_ids.json`; configured by `ITEM_IDS_PATH` in the generator. |

Example registry: `["minecraft:coal", "minecraft:emerald", "example:coin"]`.

The registry is required even for vanilla-only trades. A snapshot is currently tracked in this checkout, but exports may be Git-ignored or missing in other distributions. Supply it separately when absent. The script does not download or rebuild registries; refresh the export when the target pack changes.

**No third-party Python packages, network access, Java, Minecraft installation or mod source checkout are required to generate files.** No stack-limit, equipment-eligibility or enchantment-registry export is required. VTP handles native enchanting at runtime. The source links below are references, not execution dependencies.

Using the output separately requires a compatible VillagersTradingPlus/NeoForge 1.21.1 installation, the referenced items, and the installed datapack. Trades that depend on KubeJS item changes also require those changes in the running pack; KubeJS is not a generator dependency.

## Commands and destinations

From the repository root:

```powershell
python scripts/generate_villager_trades.py --csv docs/trade/custom_trades.csv
```

The generator's only input option is required `--csv PATH`. Registry and output paths are declared near the top of `scripts/generate_villager_trades.py`; edit these declarations to change them:

| Declaration | Meaning |
| --- | --- |
| `ITEM_IDS_PATH` | Required registry JSON: `docs/loot_docs/minecraft_item_ids.json`. |
| `OUTPUT_DIR` | Final profession JSON directory: `sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades/`. Receives profession files directly. |
| `REPORT_DIR` | Directory for `summary.txt` and `skipped_rows.csv`: `docs/trade/`. |

These declarations use `PROJECT_ROOT`, so paths stay anchored to the repository containing the script, independently of the shell's working directory. A relative `--csv` path is relative to the working directory. The generator and updater have no registry/output/report path flags. Run `--help` for the CLI reference.

`--max-trades` has been removed. Manage `trade_offers_per_level` in the game's `config/villagertradingplus/villagertradingplus-1.0-config.json5`; its default is **2**. The generator does not read or modify mod configuration. The mod's global price settings also apply at runtime; their neutral defaults preserve the configured starting prices.

## Update the local CSV from Google Sheets

[`update_villager_trades_csv.py`](../../scripts/update_villager_trades_csv.py) downloads the published sheet into the local snapshot. From the repository root:

```powershell
# Download only
python scripts/update_villager_trades_csv.py

# Download, then generate definitions and reports
python scripts/update_villager_trades_csv.py --generate
```

| Option | Meaning |
| --- | --- |
| `--url` | Public HTTPS CSV URL. `DEFAULT_URL` inside the updater supplies the [published trade tab, gid 1491219249](https://docs.google.com/spreadsheets/d/e/2PACX-1vQia7-u4C_ndmDlBPGnJtwQHKPnguriEG7othqUp6zV6MmXRjz7QxIRVh__ylkEny0G5PAGOOt3Z8E4/pub?gid=1491219249&single=true&output=csv) when this option is omitted. |
| `--dest` | Local CSV filename, defaulting to repository `docs/trade/custom_trades.csv`. The updater has no `--csv` option. |
| `--generate` | Run the existing generator with the downloaded snapshot, including when the downloaded bytes are unchanged. |

```powershell
python scripts/update_villager_trades_csv.py --dest docs/trade/custom_trades.csv --generate
```

From inside the `scripts` directory, use:

```powershell
python update_villager_trades_csv.py --dest "D:\keep\mods\Minecraft\rabid_balance\docs\trade\custom_trades.csv" --generate
```

The updater requires **Python 3.10+, network access to the published HTTPS CSV, and write access to the destination directory**. It uses only the standard library and needs no Google account, OAuth credentials or third-party packages. Publish the selected tab using **Link / CSV**; supply a different published URL with `--url` when moving sheets. Requests follow redirects and use a 30-second network timeout. Publishing changes may not appear immediately.

Download-only use does not need an existing CSV, item registry, Minecraft installation or mod checkout. `--generate` additionally needs the sibling generator script and its item registry, as documented above, and uses the paths declared inside that generator. The generator can still be run separately without network access against the saved CSV.

Before writing, the updater checks UTF-8/BOM decoding, CSV quoting, unique trimmed headers, all eight required columns and at least one populated trade row. HTML/error pages and invalid exports are rejected. Individual trade values, incomplete rows and inconsistent record widths are left to the generator's diagnostics. Downloaded bytes are preserved exactly, without rewriting or normalizing cells. A `type` value alone does not make an empty scaffold a populated trade.

When bytes change, the previous local CSV is saved as **`custom_trades.csv.bak`** (or `DEST.bak` for a custom destination) and verified before the new CSV replaces it. This is one rolling backup, not an archive. The first download creates no backup; identical downloads leave the CSV and backup untouched. Temporary sibling files and atomic replacements protect each write. CSV backups in `docs/trade` are Git-ignored. Restore a previous snapshot by copying the `.bak` over the CSV.

Failure behavior:

- Download, validation or backup failure leaves the current CSV in place and does not start generation. There is no fallback that silently generates from an older snapshot.
- If final CSV replacement fails, the previous CSV remains in place with its verified backup.
- If generation fails, the downloaded CSV and any backup remain available for inspection. The generator controls its own output rollback; the updater reports that downloading succeeded but generation failed.
- Expected updater failures print friendly errors without tracebacks and return **1**; argument errors return **2**. A completed generator's nonzero exit code is propagated. Success returns **0**.

For network failures, check connectivity and `--url`. For HTML, missing headers or an empty export, check the published tab and CSV format. For file errors, close open files, check permissions/free space, or choose another `--dest`. Destination/backup links, junctions, directories and collisions with the updater, generator or registry are rejected.

## CSV contract

Required headers, in any order:

```csv
profession,trade_level,buy,reward,type,max_uses,villager_experience,price_multiplier
```

Surrounding header whitespace is trimmed; names otherwise match exactly and must be unique. Legacy camelCase headers are not aliases. `Completed` and other extra columns are ignored and do not gate generation.

For ordinary trades (empty `type`), `buy` is what the player gives the villager and `reward` is what the villager gives the player. Enchanted types change those fields' interpretation as described below. Ordinary/equipment stack grammar:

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
- Source order within each tier and duplicate trades are preserved. Ordinary trades allow at most two input stacks and one output stack; enchanted equipment allows one base-cost stack and one output stack.
- Rows with empty `buy`, `reward`, `max_uses`, `villager_experience` and `price_multiplier` are ignored as scaffolds, even if profession, level or checkbox fields are populated. Blank records are also ignored. Short/long records and partially populated trades are reported.

Stack quantities are written as supplied, with no vanilla stack-size inference, clamping or injected item components. The installed pack's actual item definitions determine what the mod accepts. In this pack, the [KubeJS startup script](../../scripts/kubejs/startup_scripts/vanilla.js) sets bowl foods to eight; actual trade behavior remains an in-game check.

## Native enchanted trades

Use the required `type` column to select native enchanting explicitly. Leave it empty for ordinary trades. The two supported values also accept the `villagertradingplus:` prefix; generated types always include that namespace. Other nonempty values are skipped with `unsupported_type` diagnostics.

| `type` | `buy` example | `reward` example | Generated fields |
| --- | --- | --- | --- |
| Empty | `8 coal` | `emerald` | Ordinary `buy`/`reward`, or `input_a`/`input_b`/`sell` for two inputs. |
| `sell_enchanted_tool` | `14 emerald` | `diamond_leggings` | `basePriceIn` from `buy`, `sell` from `reward`. |
| `sell_enchanted_book` | `emerald` or `example:coin` | Empty or ignored text | `currency: {"item": "minecraft:emerald"}` or the specified registered currency. |

For equipment, supply a fixed base cost and the **actual item ID**. VTP rolls enchanting power from 5 through 19, uses Minecraft's enchanting helper and the shared `minecraft:on_traded_equipment` pool, and sets the starting cost to `min(base cost + rolled power, 64)`. For example, `14 emerald` produces a starting range of 19–33 emeralds before other price adjustments. Python neither rolls enchantments nor derives a base cost from a range. Missing costs, invalid IDs, annotations and multiple stacks are reported.

Equipment eligibility is deliberately left to VTP. Any registered item can be submitted to the native equipment type, including modded items; an unsuitable item may remain unenchanted. The generator uses no equipment allowlist or additional metadata export.

For native books, `buy` is a **currency ID only**, with the usual `minecraft:` namespace default. Quantities (even `1 emerald`), ranges, `+` inputs, annotations, unknown IDs and air are rejected. Currency is required and has no fallback. `reward` is ignored entirely, including malformed contents. VTP always produces one enchanted book and adds one plain book as the second input; the implicit `minecraft:book` and `minecraft:enchanted_book` must be in the registry.

VTP selects a book enchantment from `minecraft:tradeable`, chooses a level within that enchantment's native bounds, and computes its randomized price. The price is `2 + 3*level + random(0 through 4+10*level)`, doubled for `minecraft:double_trade_price` and capped at 64. No enchantment level or fixed price is read from the CSV. Both enchanted types preserve `max_uses`, `villager_experience` and `price_multiplier`.

No enchanted behavior is inferred from `reward`. An empty-type row containing `enchanted_book` follows ordinary validation and is reported as requiring an explicit type; an ID such as `enchanted_diamond_leggings` is never repaired. Use `diamond_leggings` with `type=sell_enchanted_tool`.

## Deferred and malformed rows

The generator skips and reports unknown IDs, placeholders, malformed quantities, invalid numbers, incomplete fields, multiple outputs and unsupported annotations. It also defers:

- Explicit enchantments, custom book pools, fixed levels and per-trade enchantment restrictions.
- Boat/color/banner selection groups and dyed-gear shorthand.
- Suspicious stews, potions, tipped arrows and ominous bottles requiring effect/amplifier data.
- Filled/explorer maps requiring destinations.
- Dye pair packs and multi-output fisherman anomalies, without inventing workarounds.

Ranges such as `17-34 emerald` and `8–22 emerald` receive `unsupported_range` diagnostics. They may describe possible native prices rather than independent random quantities. The generator never samples a range, expands it into alternatives, derives a base price, or selects an endpoint. Equal-bound ranges are also rejected. Invalid bounds and unknown items are reported independently. Native equipment needs an explicit fixed base cost; native books need only a currency ID.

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

Each definition includes all five tier arrays. Ordinary single-input rows become `villagertradingplus:buy_item` with `buy` and `reward`, including when emeralds are the input. Ordinary two-input rows become `villagertradingplus:multi_input` with `input_a`, `input_b` and `sell`. Explicit enchanted types use the native fields above. Every trade explicitly includes the three CSV settings. No CVT `removeOtherTrades`, `maxTrades`, `itemKey`, `amount` or `amountRange` fields are emitted.

## Reports, ownership and recovery

`skipped_rows.csv` is UTF-8 with a BOM. Its columns are `csv_row`, `profession`, `trade_level`, `field`, `original_value`, `reason_code` and `explanation`. Row numbers are logical CSV records with header = 1; a quoted multiline cell remains one record. Original cell text is retained. One skipped row can produce multiple diagnostics.

`summary.txt` follows the readable `label: value` and indented-section style of `resolved_loot_v10_report.txt`. It records input paths, both destinations, target/source versions, row counts, profession and issue totals, and owned filenames. Count sections sort by descending total then name. It has no timestamp, so identical inputs and options produce identical bytes.

```text
input_rows = generated_trades + skipped_rows + ignored_rows
```

The summary's `ownership format: vtp-v1`, target backend, matching directories and final `generated files:` section establish ownership. This ownership-format identifier remains unchanged in generator version `2.0`, so valid V1 reports remain usable without migration or archiving. Keep it intact with the reports. Reruns replace owned outputs and remove only stale owned profession files. Unrelated files and `.cvt_v1.bak` backups are preserved. A conflicting unowned filename, invalid summary, mismatched directories, input/output collision, link or junction is rejected before output mutation.

CVT output/layout migration is deliberately absent. An active CVT text report or recognized former JSON report requires archiving the old reports or selecting a fresh report directory. The initial rewrite already archived these four files by appending `.cvt_v1.bak`:

- The old generator and `test_generate_villager_trades.py` in `scripts/`.
- The old `summary.txt` and `skipped_rows.csv` here.

Their bytes were verified before and after replacement. They remain for the user to delete after testing; backups are not automatically removed or discovered as tests. Old CVT config files, if present elsewhere, are not migrated or deleted.

Inputs and the entire CSV are checked before writes. Expected fatal failures print a concise `Error:` naming the file and corrective action, with no traceback. Missing arguments, unknown options and invalid CLI syntax return **2**; fatal input/output failures return **1**; successful processing, even with skipped rows or no generated trades, returns **0**.

| Problem | Corrective action |
| --- | --- |
| Missing/unreadable CSV or registry | Check the named path, encoding and permissions; supply `--csv PATH` or restore the registry at `ITEM_IDS_PATH` in the generator. |
| Empty/malformed/wrongly structured registry | Supply a nonempty JSON list of lowercase namespaced IDs. |
| Missing/duplicate headers or broken quoting | Fix or re-export the input CSV; existing outputs remain unchanged. |
| Unknown items or unsupported rows | Correct the source data or defer that feature; inspect all diagnostics. |
| Missing/unsupported `type` | Re-export with the required header; leave ordinary rows empty or select a supported enchanted type. |
| Invalid book currency | Put only a registered item ID in `buy`, without a quantity, range or plain-book input. |
| Legacy, invalid or mismatched ownership report | Archive legacy reports, restore the matching VTP summary, or configure a fresh `REPORT_DIR` in the generator. |
| Unowned output conflict | Preserve the existing file and use another destination, or restore its valid ownership report. |
| Locked files, permission errors or full disk | Close the files, check permissions/free space, or choose another output/report directory. |

Temporary files beside each destination support safe replacement across drives. The summary is committed last. Ordinary commit failures restore replaced and removed files in both destinations. If restoration itself fails, the error identifies the retained `.vtp-write-*/original` backups for manual recovery. The generator never cleans unrelated datapack directories.

## Source contract and verification

Target: [VillagersTradingPlus 1.1.1 / NeoForge 1.21.1](https://modrinth.com/mod/villagerstradingplus/version/1.1.1%2Bmc1.21.1-neoforge), source commit [`eb1913f721dd9c0b7f349098d71f342ed164d6f8`](https://github.com/finallion/VillagersTradingPlus/tree/eb1913f721dd9c0b7f349098d71f342ed164d6f8). The pinned source controls the generated field names and loader path. The former CVT `amountRange` behavior does not apply to VTP output.

Run:

```powershell
python -B -m unittest discover -s scripts -p '*villager_trades*.py' -v
```

Tests cover ordinary and native enchanted schemas, currency grammar, ignored book rewards, equipment validation, dependencies, diagnostics, ownership, deterministic regeneration and rollback, including recovery when rollback itself fails. Updater tests cover mocked HTTP/download failures, structural validation, exact-byte backups, unchanged snapshots, write failures, CLI behavior and real-generator integration. End-to-end checks use the configured registry, CSV and output/report paths and regenerate owned outputs there; malformed-input and write-failure fixtures are isolated. Tests do not assert particular configured locations. The updater integration reuses the current local CSV bytes through a mocked download; no live download is required.

Generation counts describe the current editable CSV and are recorded in `summary.txt`. The live-CSV integration test checks accounting, schema, registry membership and determinism rather than freezing historical counts; fixed test fixtures check conversion behavior.

Verified parseable generated JSON, registered output IDs, accurate report rows, deterministic reruns, unchanged CSV/registry/pack metadata and intact backups. In-game loading, actual purchases and KubeJS-adjusted stack behavior remain **pending**.
