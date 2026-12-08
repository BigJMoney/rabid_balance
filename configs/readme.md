This folder contains configs for my scripts, as well as Minecraft mod configs. Mod configs will be occasionally dumped here from my game.

## Villager explorer-map lookup

`trade_sell_map.json` is used by the trade generator only for explicit `sell_map` CSV rows. Its path is declared as `SELL_MAP_CONFIG_PATH` in the generator; there is no CLI override. Other trades and updater download-only use do not require it. Missing or invalid required config files fail before generated outputs change.

Use a nonempty UTF-8 JSON array (an optional BOM is supported). Each entry has exactly four string fields:

- `item`: a unique lowercase fully namespaced lookup key, such as `minecraft:woodland_explorer_map`. It is not required to be a registered item.
- `structure_id`: a structure-tag identifier without `#`, such as `minecraft:on_woodland_explorer_maps`.
- `name`: a translation key, such as `filled_map.mansion`; an empty string retains the default map name.
- `decoration`: a map-decoration identifier, such as `mansion` or `minecraft:mansion`.

Omitted namespaces on `structure_id` and `decoration` become `minecraft:` in generated definitions. Validation checks JSON/config structure, duplicate keys and identifier syntax; it does not check destination tags, translations or decoration registration. Every entry is validated on first load, including unused entries. Fix errors in the lookup or change `SELL_MAP_CONFIG_PATH` in the generator. The generator and updater protect this path from accidental replacement even when it is not loaded.

For CSV syntax, commands and runtime behavior, see the [trade README](../docs/trade/README.md#explorer-maps).
