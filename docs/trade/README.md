# CSV-to-VillagersTradingPlus generator (V5)

[`generate_villager_trades.py`](../../scripts/generate_villager_trades.py) converts ordinary trades, tagged purchases/sales, native enchanted trades, randomly dyed equipment, native random potion trades and explorer-map trades into **VillagersTradingPlus 1.1.1 for NeoForge / Minecraft 1.21.1** profession definitions. Reward components support suspicious stews and other manually supplied item data. Invalid or deferred rows are skipped and fully reported. The source CSV is never edited.

Existing `.cvt_v1.bak` files remain outside generator ownership for the user to remove. See [PLAN.md](PLAN.md) for the long-term project roadmap.

## Required execution dependencies

| Dependency | Purpose and format | Configured location or input option |
| --- | --- | --- |
| Python 3.10 or later | Runs the standalone generator. Check `python --version`. | Your Python interpreter; invoke the script with it. |
| Trade CSV | UTF-8, optionally with a BOM, containing the required headers and at least one data record. | Required `--csv PATH`; no implicit CSV filename. Current input: `docs/trade/custom_trades.csv`. |
| Item registry JSON | A nonempty JSON list of lowercase namespaced item-ID strings from the target pack, including its modded items. Used to reject unknown IDs. | Repository `docs/loot_docs/minecraft_item_ids.json`; configured by `ITEM_IDS_PATH` in the generator. |
| Item-to-tags export, conditional | A nonempty JSON object mapping namespaced item IDs to lists of namespaced item-tag IDs. Required for tagged or random-dyed trades; validates tag members and `minecraft:dyeable` membership. | Repository `docs/loot_docs/item_tags_by_item-with_loot_tags.json`; configured by `ITEM_TAGS_PATH` in the generator. No CLI override. |
| Sell-map lookup, conditional | A nonempty UTF-8/BOM JSON array mapping unique lookup keys to destination tags, translation keys and decorations. Required only for attempted populated `sell_map` rows. | Repository `configs/trade_sell_map.json`; configured by `SELL_MAP_CONFIG_PATH` in the generator. No CLI override. |

Example registry: `["minecraft:coal", "minecraft:emerald", "example:coin"]`.

The registry is required even for vanilla-only trades. A snapshot is currently tracked in this checkout, but exports may be Git-ignored or missing in other distributions. Supply it separately when absent. The script does not download or rebuild registries; refresh the export when the target pack changes.

Example item-to-tags export: `{"minecraft:white_wool": ["minecraft:wool"], "minecraft:leather_leggings": ["minecraft:dyeable"]}`. Use lowercase namespaced IDs without `#` in this JSON. Empty membership lists are allowed; repeated memberships are deduplicated. Item membership in the item registry is checked for referenced tags, so unrelated snapshot entries do not invalidate ordinary trades. Refresh both exports when the target pack changes. Validation reflects the supplied snapshot; the installed pack's runtime tags must match it.

The tag export is loaded only for attempted tagged or random-dyed trades. Ordinary/V2-only runs, type-only scaffolds and ignored random-book rewards do not need it. When required, missing/unreadable/invalid exports fail before writing outputs with a corrective `ITEM_TAGS_PATH` message and no traceback. The sell-map lookup is loaded once only when an explicit populated map trade is attempted; other trades and type-only scaffolds do not require it. Its failures similarly identify the file and `SELL_MAP_CONFIG_PATH` before output mutation. Neither structure-tag nor map-decoration registry exports are required: map config validation checks syntax/structure only. Download-only updater use requires none of these files, but protects all configured dependency paths from accidental CSV replacement, even when they are not loaded.

**No third-party Python packages, network access, Java, Minecraft installation or mod source checkout are required to generate files.** No separate stack-limit or enchantment-registry export is required. Dyeability uses the item-to-tags export; VTP handles native enchanting eligibility at runtime. The source links below are references, not execution dependencies.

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
| `ITEM_TAGS_PATH` | Conditional item-to-tags export: `docs/loot_docs/item_tags_by_item-with_loot_tags.json`. |
| `SELL_MAP_CONFIG_PATH` | Conditional explorer-map lookup: `configs/trade_sell_map.json`. |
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

Before writing, the updater checks UTF-8/BOM decoding, CSV quoting, unique trimmed headers, all nine required columns and at least one populated trade row. HTML/error pages and invalid exports are rejected. Individual trade values, component shorthand, incomplete rows and inconsistent record widths are left to the generator's diagnostics. Downloaded bytes are preserved exactly, without rewriting or normalizing cells. A `type` value alone does not make an empty scaffold a populated trade; a nonempty `reward components` cell does.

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
profession,trade_level,buy,reward,type,max_uses,villager_experience,price_multiplier,reward components
```

Surrounding header whitespace is trimmed; names otherwise match exactly and must be unique. Legacy camelCase headers are not aliases. `Completed` and other extra columns are ignored and do not gate generation.

For ordinary trades (empty `type`), `buy` is what the player gives the villager and `reward` is what the villager gives the player. Explicit types change those fields' interpretation as described below. Ordinary/equipment stack grammar:

| Cell | Meaning |
| --- | --- |
| `coal` | One `minecraft:coal`. |
| `8 coal` | Eight `minecraft:coal`. |
| `8 minecraft:coal` | Same, explicitly namespaced. |
| `1 example:coin` | A registered item from the specified namespace. |
| `1 emerald + 5 bowl` | Two input stacks, allowed only in `buy`, preserving their order. |
| `5 rabbit_stew` | Five items, without imposing a vanilla stack limit. |

Names are case-sensitive. An omitted namespace is `minecraft:`. Every actual item must exist in the supplied registry; air is rejected. For explicit `sell_map` rows, the reward identifies a config lookup entry instead of a registered item. Names such as `raw_cod` and `empty_map` are reported, never corrected or substituted. Explicit registered colors, concrete boat IDs and ordinary items such as `enchanted_golden_apple` are supported.

- Professions are the 13 vanilla trading professions: armorer, butcher, cartographer, cleric, farmer, fisherman, fletcher, leatherworker, librarian, mason, shepherd, toolsmith and weaponsmith. The `minecraft:` namespace is optional.
- `trade_level` is an integer 1–5, mapped to novice, apprentice, journeyman, expert and master.
- Quantities and `max_uses` are positive Java 32-bit integers. `villager_experience` is a nonnegative Java 32-bit integer. `price_multiplier` is finite, nonnegative and within Java float limits.
- Source order within each tier and duplicate trades are preserved. Ordinary concrete trades allow at most two input stacks and one output stack. Tagged, enchanted-equipment and random-dyed trades allow one input stack and one output stack.
- Rows with empty `buy`, `reward`, `max_uses`, `villager_experience`, `price_multiplier` and `reward components` are ignored as scaffolds, even if profession, level, type or checkbox fields are populated. Blank records are also ignored. Short/long records and partially populated trades are reported.

Stack quantities are written as supplied, with no vanilla stack-size inference or clamping. Components are emitted only when supplied through `reward components`. The installed pack's actual item definitions determine what the mod accepts. In this pack, the [KubeJS startup script](../../scripts/kubejs/startup_scripts/vanilla.js) sets bowl foods to eight; actual trade behavior remains an in-game check.

## Native enchanted trades

Use the required `type` column to select native enchanting explicitly. Leave it empty for ordinary/tagged trades. The two enchanted values below and `sell_dyed_armor` also accept the `villagertradingplus:` prefix; generated types always include that namespace. Other nonempty values are skipped with `unsupported_type` diagnostics.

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

## Tagged purchases and sales

Leave `type` empty and write `[quantity] #tag_id` in one side of the trade. Omitted quantities default to one and omitted namespaces to `minecraft:`. The generator emits `tag` without the `#`, alongside the supplied `count`.

| `buy` | `reward` | Generated definition |
| --- | --- | --- |
| `1 emerald` | `9 #minecraft:wool` | `sell_tagged_item`, with `buy` as `priceIn` and `reward` as `sell`. |
| `1 #minecraft:boats` | `1 emerald` | `buy_tagged_item`, retaining `buy` and `reward`. |
| `4 emerald` | `#c:loom_patterns` | A random banner-pattern item sale. |
| `1 emerald` | `11 #minecraft:wool_carpets` | A random carpet sale using the pack's tag membership. |

These are **item tags**, not block or banner-pattern-registry tags. The export determines membership for validation. Unknown/empty tags receive `unknown_or_empty_tag`; if any referenced member is unknown, air or requires deferred metadata, the whole row is skipped with the member diagnostics. A supplied reward-component patch permits metadata-bearing reward members; its compatibility with each member is not checked. Input restrictions remain unchanged. Members are never silently filtered, and the emitted tag is never rewritten.

VTP chooses one member uniformly when the offer is generated; it remains the selected item for repeated purchases. A tagged input does not mean the villager accepts all tag members interchangeably. Runtime tag additions/removals affect selection, so custom datapack tags can define narrower groups without generator changes.

Use exactly one tagged side, one concrete stack on the other side and one input/output stack. Two-sided tags, tagged multiple-input trades, multiple outputs and annotations are skipped/reported. Do not specify `buy_tagged_item` or `sell_tagged_item` in `type`; inference selects them. Tags do not override enchanted/dyed types; tags in their active fields are rejected. Random-book `reward` remains ignored.

The generator preserves positive requested quantities. VTP bounds tagged counts to 64 and the selected item's effective stack limit. For boats or beds that still stack to one, a larger tagged count becomes one at runtime. Supply a one-boat trade in the CSV or change the pack's effective stack limit; the generator does not rewrite quantities or alter item components.

## Random dyed equipment

Use `type=sell_dyed_armor` (optionally namespaced), a concrete cost such as `4 emerald` in `buy`, and an actual item ID such as `leather_leggings` in `reward`. The generator emits `priceIn` and `sell` and preserves uses, XP, multiplier and stack counts. The reward must be registered and present in `minecraft:dyeable` in the export; otherwise the row is skipped with `not_dyeable` and any other detectable issues.

VTP performs native dye blending: one random dye, an independent 30% chance of another and an independent 20% chance of another. Python samples no colors. Tags in these stacks and dedicated color/enchantment combination syntax remain outside scope. Manually supplied components are passed through, but the native dye/enchantment operation can overwrite related component values. IDs such as `dyed_leather_pants` and `leather_tunic` are not repaired; use real registry IDs.

## Reward components

The required column **`reward components`** always describes the item the player receives. Leave its cells empty when no patch is needed. It never restricts or changes items supplied by the player. No `buy components` column is supported.

Use comma-separated `key=value` assignments without surrounding braces or parentheses. Objects use `{key=value, ...}`; lists use `[value, ...]`. The syntax is recursive, with no separate raw-JSON input mode:

```text
suspicious_stew_effects=[{id=night_vision, duration=100}]
potion_contents={custom_effects=[{id=minecraft:speed, duration=1800, amplifier=0}]}
custom_data={note="Bring emeralds, please", label="Set [A]", rule="a=b"}, example:marker=true
custom_data={number=100, text="100", enabled=true, label="true"}
```

Values can be bare strings, double-quoted strings, finite JSON numbers, `true`, `false`, `null`, objects or lists. Quote strings containing whitespace or structural delimiters (`,`, `{`, `}`, `[`, `]`, `=`), or to force numeric/boolean-looking values to remain strings. Colons are not delimiters, so namespaced IDs need no quotes. Quoted strings use JSON escapes such as `\"`, `\\` and `\n`. Empty nested objects/lists and quoted empty strings are allowed. Trailing commas, duplicate keys, malformed nesting, invalid escapes and nonfinite numeric values are reported as `invalid_components` with a character position. A numeric token uses JSON number syntax; other bare tokens are strings.

The parser produces the stack's `components` JSON object, preserving supplied names and values. It does **not** add namespaces, durations or defaults, and performs **no semantic component validation**: component names, effects, duration/amplifier bounds, field types, item compatibility and registry references inside components are left to Minecraft/VTP. Missing durations are not Python errors. No component/effect registry export is required. Minecraft's codecs still apply at runtime; VTP can log an error and use an item without an invalid patch. Syntactically valid output is not a guarantee that the supplied component data works in game.

Routing follows the actual output stack:

| Trade | Destination |
| --- | --- |
| `buy_item`, `buy_tagged_item` | `reward.components` |
| `multi_input`, `sell_tagged_item`, `sell_enchanted_tool`, `sell_dyed_armor` | `sell.components` |
| `sell_enchanted_book`, `sell_potion`, `sell_map` | Nonempty components are skipped/reported as `component_conflict`; these factories construct their own output. |

A supplied patch permits registered metadata-bearing rewards such as suspicious stew, potion, tipped arrow, enchanted book or filled map. Python neither supplies missing metadata nor generates map destinations, enchanting rules or other semantic helpers. The ordinary item registry, air rejection, counts and tag-combination restrictions still apply. Without a patch, the existing metadata-required items remain deferred. Native random-book `reward` contents remain ignored; its separate component column is checked for conflicts.

For a stew trade, leave `type` empty, put `emerald` in `buy`, `3 suspicious_stew` in `reward`, and `suspicious_stew_effects=[{id=night_vision, duration=100}]` in `reward components`. Effect durations use Minecraft ticks when the codec expects them; 100 ticks is five seconds. When editing CSV directly, quote cells containing commas and double embedded quotes using normal CSV escaping; Google Sheets export handles this for you. Old inline annotations such as `suspicious_stew (night_vision)` remain unsupported and are never migrated automatically.

Ominous bottles are ordinary items without mandatory components. For example, `buy=ominous_bottle`, `reward=2 emerald`, blank `type` and blank `reward components` makes the cleric buy all bottle amplifier levels at the same price. The generator adds no level-specific matching or dynamic payment.

## Native random potions and tipped arrows

Use `type=sell_potion` or `villagertradingplus:sell_potion`, with exactly two concrete inputs in **price + conversion item** order:

| Field | Arrow example | Bottle example |
| --- | --- | --- |
| `buy` | `2 emerald + 4 arrow` | `2 emerald + potion` |
| `reward` | `4 tipped_arrow` | `potion` |
| `reward components` | Empty | Empty |

The generator maps the first input to `priceIn`, the second to `convertible`, and the reward to `sell`, retaining counts and common settings. Each stack must have a registered non-air item ID and a positive fixed count. Tags, ranges, annotations, missing/extra inputs and multiple outputs are reported. Python does not infer recipes, validate sensible item combinations or enforce conversion ratios.

VTP chooses a potion uniformly from its runtime registry entries that have effects and are recognized as brewable. Selection happens when an offer is created; repeated purchases retain that selected potion. A conversion input of `potion`, `splash_potion` or `lingering_potion` specifically requires the water variant at runtime. The native factory rebuilds its output with the selected potion and drops configured components, so a nonempty component cell is rejected rather than silently discarded.

Native selection has no per-trade minor/weak-potion pool or half-duration transformation. Player-crafted weak potions remain a separate pack feature; the cleric's native trade sells random regular potions. Modded registered brewable potions may also enter VTP's runtime pool. Fixed potion results can instead be described manually through ordinary reward components; no dedicated potion shorthand or duration calculation is provided.

## Explorer maps

Use `type=sell_map` or `villagertradingplus:sell_map`. No map-specific CSV columns are needed:

```text
type:               sell_map
buy:                10 emerald + map
reward:             1 woodland_explorer_map
reward components:  [empty]
```

Exactly two concrete input stacks are required: the first becomes VTP's `priceIn`, the second its `buy`. Both use the existing count/namespace defaults, Java-integer bounds, item registry and air checks. VTP requires no particular currency or compass: `minecraft:map` is a valid empty-map input, and `empty_map` is not a corrected alias. Inputs are consumed normally; VTP creates a new explorer map. Python preserves requested counts without stack-limit inference.

The reward uses the same fixed-count/identifier grammar but selects an entry by its `item` key in [`trade_sell_map.json`](../../configs/trade_sell_map.json). Its omitted namespace defaults to `minecraft:`. The lookup key does not have to exist in the item registry. Require exactly one map, with omitted count or `1`; other counts receive `invalid_map_count`. Missing lookup keys receive `unknown_map`. Tags, ranges, annotations, missing/extra inputs and multiple outputs are reported. Behavior is never inferred from the reward alone: a blank-type `woodland_explorer_map` remains an ordinary unknown item. The implicit `minecraft:filled_map` output must exist in the item registry.

The config is a nonempty JSON array, optionally with a UTF-8 BOM. Each entry has exactly four string fields:

```json
[
  {
    "item": "minecraft:woodland_explorer_map",
    "structure_id": "minecraft:on_woodland_explorer_maps",
    "name": "filled_map.mansion",
    "decoration": "mansion"
  }
]
```

`item` must be a unique lowercase fully namespaced lookup key. `structure_id` is a structure-tag identifier **without `#`**, despite the field name. It and `decoration` accept omitted namespaces, which become `minecraft:` in output. `name` is a translation-key string; an empty string retains VTP's default map name. Duplicate JSON keys or lookup keys, missing/extra fields, wrong types and malformed identifiers are fatal config errors. The complete config, including unused entries, is validated on first load.

Only JSON/config structure and identifier syntax are checked. Python does not resolve structure tags, check destination availability, validate registered decoration types or look up translations. Thus a syntactically valid unknown decoration is emitted; VTP may warn and fall back to `red_x`. Using a texture path as the decoration does not register a new marker. No icon registration, resource-pack remapping, MoreJS output or registry exports are added.

Generated trades contain `priceIn`, `buy`, `structure_id`, `name`, `decoration` and the existing three settings. The lookup's `item` is not emitted; there is no `reward`, `sell` or output-count field. Nonempty `reward components` is a `component_conflict`, because this factory constructs its own output. Independently detectable component syntax and other row issues are still reported.

At runtime VTP searches around the villager using radius parameter `100` and skipping already-located structures. When it finds a destination, it creates a scale-2 exploration map, adds the selected marker and translated title, and returns that map in the offer. Repeated purchases retain the selected map. No destination found means no offer is created. These fixed search/scale settings are not exposed by the pinned JSON contract. Runtime searches, titles, markers and purchases require target-instance testing.

## Deferred and malformed rows

The generator skips and reports unknown IDs, placeholders, malformed quantities, invalid numbers, incomplete fields, multiple outputs and unsupported annotations. It also defers:

- Dedicated explicit-enchantment rules, custom book pools, fixed levels and per-trade enchantment restrictions.
- Annotation-based selection groups, weighted custom groups, dedicated fixed-color syntax and dyed-gear shorthand. Use generic item tags, native types or manually supplied reward components instead.
- Suspicious stews, potions and tipped arrows without supplied reward components or an applicable native trade type.
- Explorer-map rows without explicit `sell_map` and a lookup entry; custom search controls and other map-generation backends. Manually supplied ordinary filled-map components remain unchecked for completeness.
- Dye pair packs and multi-output fisherman anomalies, without inventing workarounds.

Ranges such as `17-34 emerald` and `8–22 emerald` receive `unsupported_range` diagnostics. They may describe possible native prices rather than independent random quantities. The generator never samples a range, expands it into alternatives, derives a base price, or selects an endpoint. Equal-bound ranges are also rejected. Invalid bounds and unknown items are reported independently. Native equipment needs an explicit fixed base cost; native books need only a currency ID.

Every independently detectable issue is collected before the whole row is skipped. Python emits supplied component data without semantic guarantees and rejects native factory conflicts before writing the trade.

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

Each definition includes all five tier arrays. Ordinary concrete single-input rows become `villagertradingplus:buy_item` with `buy` and `reward`, including when emeralds are the input. Ordinary two-input rows become `villagertradingplus:multi_input` with `input_a`, `input_b` and `sell`. Tagged and explicit enchanted/dyed/potion/map types use the native fields above. Every trade explicitly includes the three CSV settings. No CVT `removeOtherTrades`, `maxTrades`, `itemKey`, `amount` or `amountRange` fields are emitted.

## Reports, ownership and recovery

`skipped_rows.csv` is UTF-8 with a BOM. Its columns are `csv_row`, `profession`, `trade_level`, `field`, `original_value`, `reason_code` and `explanation`. Row numbers are logical CSV records with header = 1; a quoted multiline cell remains one record. Original cell text is retained. One skipped row can produce multiple diagnostics.

`summary.txt` follows the readable `label: value` and indented-section style of `resolved_loot_v10_report.txt`. It records input paths (including `item tags` and `sell-map config` when those dependencies are used), both destinations, target/source versions, row counts, profession and issue totals, and owned filenames. Count sections sort by descending total then name. It has no timestamp, so identical inputs and options produce identical bytes.

```text
input_rows = generated_trades + skipped_rows + ignored_rows
```

The summary's `ownership format: vtp-v1`, target backend, matching directories and final `generated files:` section establish ownership. This identifier remains unchanged in generator version `5.0`, so valid V1–V4 reports remain usable without migration or archiving. Keep it intact with the reports. Reruns replace owned outputs and remove only stale owned profession files. Unrelated files and `.cvt_v1.bak` backups are preserved. A conflicting unowned filename, invalid summary, mismatched directories, input/output collision, link or junction is rejected before output mutation. The tag-export and map-config paths are protected even when not loaded.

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
| Missing/unsupported `type` | Re-export with the required header; leave ordinary/tagged rows empty or select a supported enchanted/dyed/potion type. |
| Missing `reward components` header | Add the exact header in the source sheet and re-export/publish; blank cells are valid. V4 does not edit or migrate the CSV. |
| `invalid_components` | Fix the named cell's assignment syntax and quoting; inspect the character position. |
| `component_conflict` | Leave components empty for native books/potions/maps, or use an ordinary trade for a fixed component-bearing reward. |
| Missing/unreadable/invalid sell-map config | Restore its nonempty array with the four required fields or edit `SELL_MAP_CONFIG_PATH`; required only for attempted populated `sell_map` rows. |
| `unknown_map` | Correct the reward lookup key or add its definition to the map config; the generator never creates a placeholder filled map. |
| `invalid_map_count` | Omit the reward quantity or use `1`; the native map factory creates one map. |
| Invalid book currency | Put only a registered item ID in `buy`, without a quantity, range or plain-book input. |
| Missing/unreadable/malformed tag export | Restore the nonempty item-to-tags JSON or edit `ITEM_TAGS_PATH` inside the generator; required only for tagged/dyed processing. |
| Unknown/empty tag or invalid tag members | Correct the tag, refresh the exports, or define a suitable item tag in the pack. The generator skips the whole trade rather than filtering the tag. |
| Reward is not dyeable | Use an item present in `minecraft:dyeable`, or refresh the export after changing that tag in the pack. |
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

Tests cover ordinary, enchanted, tagged, random-dyed, native-potion and explorer-map schemas; map lookup grammar/failures and implicit outputs; recursive component grammar, output routing and native conflicts; currency/tag grammar; ignored book rewards; dyeability; conditional dependencies; member diagnostics; ownership; deterministic regeneration; and rollback, including recovery when rollback itself fails. Updater tests cover mocked HTTP/download failures, structural validation, exact-byte backups, unchanged snapshots, protected inputs, write failures, CLI behavior and real-generator integration. End-to-end checks use configured paths and regenerate owned outputs there when the current CSV has the required headers. An older CSV instead exercises the missing-header failure with unchanged outputs; valid fixtures exercise generation separately. Malformed-input and write-failure fixtures are isolated. Tests do not assert particular configured locations. The updater integration reuses the current local CSV bytes through a mocked download; no live download is required.

Generation counts describe the current editable CSV and are recorded in `summary.txt`. The live-CSV integration test checks accounting, schema, registry membership and determinism rather than freezing historical counts; fixed test fixtures check conversion behavior.

Fixture and live-CSV checks verify parseable generated JSON, concrete item/tag references, map lookup mappings, accurate report rows, deterministic reruns, unchanged inputs and intact backups. Map destination/decoration/translation existence is deliberately not checked offline. In-game component loading, stew effects, potion selection/conversion, map searches, titles, markers, unavailable destinations, actual purchases and KubeJS-adjusted stack behavior remain **pending**.
