from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_villager_trades as generator
import update_villager_trades_csv as updater


HEADERS = (
    "profession", "trade_level", "buy", "reward", "type", "max_uses",
    "villager_experience", "price_multiplier", "reward components", "Completed",
)
TIERS = ("novice", "apprentice", "journeyman", "expert", "master")


class VillagersTradingPlusTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = self.root / "trades.csv"
        self.registry = self.root / "item_ids.json"
        self.tags = self.root / "item_tags.json"
        self.maps = self.root / "sell_maps.json"
        self.output = self.root / "datapack/data/villagertradingplus/default_villager_trades"
        self.reports = self.root / "reports"
        self.ids = {
            "minecraft:coal", "minecraft:emerald", "minecraft:bowl", "minecraft:book",
            "minecraft:rabbit_stew", "minecraft:white_wool", "minecraft:enchanted_golden_apple",
            "minecraft:enchanted_book", "minecraft:suspicious_stew", "minecraft:filled_map",
            "minecraft:potion", "minecraft:splash_potion", "minecraft:lingering_potion",
            "minecraft:tipped_arrow", "minecraft:ominous_bottle", "minecraft:air", "minecraft:oak_boat", "minecraft:arrow",
            "minecraft:map", "minecraft:compass",
            "example:coin", "example:enchanted_widget", "example:dyed_widget",
        }
        self.registry.write_text(json.dumps(sorted(self.ids)), encoding="utf-8-sig")
        self.write_tags({"minecraft:white_wool": ["minecraft:wool"], "minecraft:oak_boat": ["minecraft:boats"],
                         "example:dyed_widget": ["minecraft:dyeable"]})
        self.write_maps()
        self.write_rows([{}])

    def write_rows(self, changes: list[dict], headers=HEADERS, encoding="utf-8-sig") -> None:
        self.source.parent.mkdir(parents=True, exist_ok=True)
        with self.source.open("w", encoding=encoding, newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            for change in changes:
                row = dict(profession="farmer", trade_level="1", buy="8 coal", reward="emerald",
                           type="", max_uses="10", villager_experience="2", price_multiplier="0.2", Completed="no",
                           **{"reward components": ""})
                row.update(change)
                writer.writerow(row)

    def run_generator(self) -> dict:
        return generator.generate(self.source, self.registry, self.output, self.reports, self.tags, self.maps)

    def write_maps(self, entries=None) -> None:
        if entries is None:
            entries = [{"item": f"minecraft:{kind}_explorer_map", "structure_id": f"minecraft:{tag}",
                        "name": f"filled_map.{name}", "decoration": name}
                       for kind, tag, name in (("woodland", "on_woodland_explorer_maps", "mansion"),
                                               ("ocean", "on_ocean_explorer_maps", "monument"),
                                               ("trial", "on_trial_chambers_maps", "trial_chambers"))]
        self.maps.write_text(json.dumps(entries), encoding="utf-8-sig")

    def write_tags(self, entries) -> None:
        self.tags.write_text(json.dumps(entries), encoding="utf-8-sig")

    def cli(self, *arguments: str, item_ids=None, output_dir=None) -> subprocess.CompletedProcess:
        arguments = ["--csv", str(self.source), *arguments]
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(generator, "ITEM_IDS_PATH", item_ids or self.registry), \
                patch.object(generator, "OUTPUT_DIR", output_dir or self.output), \
                patch.object(generator, "REPORT_DIR", self.reports), \
                patch.object(generator, "ITEM_TAGS_PATH", self.tags), \
                patch.object(generator, "SELL_MAP_CONFIG_PATH", self.maps), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                code = generator.main(arguments)
            except SystemExit as error:
                code = error.code
        return subprocess.CompletedProcess(arguments, code, stdout.getvalue(), stderr.getvalue())

    def document(self, profession="farmer") -> dict:
        return json.loads((self.output / f"{profession}.json").read_text(encoding="utf-8"))

    def issues(self) -> list[dict]:
        with (self.reports / "skipped_rows.csv").open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def snapshot(self) -> dict[str, bytes]:
        return {
            str(path.relative_to(self.root)): path.read_bytes()
            for path in self.root.rglob("*") if path.is_file()
            and path not in (self.source, self.registry, self.tags, self.maps)
        }

    def assert_fatal(self, result: subprocess.CompletedProcess, before: dict, text: str) -> None:
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(text, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_map_presets_schema_counts_stats_tiers_and_duplicates(self) -> None:
        self.write_rows([{"profession": "cartographer", "trade_level": str(level), "type": kind,
                          "buy": buy, "reward": reward, "max_uses": "1", "villager_experience": "15", "price_multiplier": "0.2"}
                         for level, kind, buy, reward in (
                             (3, "sell_map", "10 emerald + map", "1 woodland_explorer_map"),
                             (4, "villagertradingplus:sell_map", "15 emerald + compass", "minecraft:ocean_explorer_map"),
                             (5, "sell_map", "example:coin + 2 bowl", "trial_explorer_map"),
                             (3, "sell_map", "10 emerald + map", "1 woodland_explorer_map"))])
        original = self.maps.read_bytes()
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 4)
        tiers = self.document("cartographer")["trades"]
        expected = {"type": "villagertradingplus:sell_map", "priceIn": {"item": "minecraft:emerald", "count": 10},
                    "buy": {"item": "minecraft:map", "count": 1}, "structure_id": "minecraft:on_woodland_explorer_maps",
                    "name": "filled_map.mansion", "decoration": "minecraft:mansion", "max_uses": 1,
                    "villager_experience": 15, "price_multiplier": 0.2}
        self.assertEqual(tiers["journeyman"], [expected, expected])
        self.assertEqual(tiers["expert"][0]["buy"]["item"], "minecraft:compass")
        self.assertEqual(tiers["expert"][0]["decoration"], "minecraft:monument")
        self.assertEqual(tiers["master"][0]["priceIn"], {"item": "example:coin", "count": 1})
        self.assertEqual(tiers["master"][0]["buy"], {"item": "minecraft:bowl", "count": 2})
        self.assertEqual(tiers["master"][0]["structure_id"], "minecraft:on_trial_chambers_maps")
        self.assertEqual(tiers["novice"], [])
        self.assertEqual(summary["sell_map_config"], str(self.maps.resolve()))
        self.assertIn(f"sell-map config: {self.maps.resolve()}", (self.reports / "summary.txt").read_text(encoding="utf-8"))
        before = self.snapshot()
        self.run_generator()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.maps.read_bytes(), original)

    def test_map_config_checks_syntax_without_resolving_registry_values(self) -> None:
        self.write_maps([{"item": "example:hidden_map", "structure_id": "unknown_destination", "name": "",
                          "decoration": "example:nonexistent"},
                         {"item": "example:other_map", "structure_id": "example:missing_tag", "name": "Missing translation key", "decoration": "unknown_icon"}])
        self.write_rows([{"type": "sell_map", "buy": "emerald + map", "reward": reward}
                         for reward in ("example:hidden_map", "example:other_map")])
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 2)
        first, second = self.document()["trades"]["novice"]
        self.assertEqual(first["structure_id"], "minecraft:unknown_destination")
        self.assertEqual(first["decoration"], "example:nonexistent")
        self.assertEqual(first["name"], "")
        self.assertEqual(second["decoration"], "minecraft:unknown_icon")

    def test_map_invalid_rows_report_independent_issues(self) -> None:
        changes = [
            {"reward": "unknown_explorer_map"}, {"reward": "2 woodland_explorer_map"},
            {"reward": "0 woodland_explorer_map"}, {"reward": "2147483648 woodland_explorer_map"},
            {"reward": "2-1 unknown_map"}, {"reward": "1–2 woodland_explorer_map"},
            {"reward": "#woodland_explorer_map"}, {"reward": "woodland_explorer_map (any)"},
            {"reward": "woodland_explorer_map + ocean_explorer_map"}, {"reward": ""},
            {"buy": "emerald"}, {"buy": ""}, {"buy": "emerald +"}, {"buy": "emerald + map + bowl"},
            {"buy": "emerald + #wool"}, {"buy": "1-2 emerald + map"},
            {"reward components": "x=1"},
            {"buy": "air + example:missing", "reward": "0 unknown_map", "reward components": "x=[",
             "profession": "nitwit", "trade_level": "6", "max_uses": "0", "villager_experience": "-1", "price_multiplier": "NaN"},
        ]
        self.write_rows([{"type": "sell_map", "buy": "emerald + map", "reward": "woodland_explorer_map", **change} for change in changes])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(changes))
        last = [issue for issue in self.issues() if issue["csv_row"] == str(len(changes) + 1)]
        self.assertTrue({"empty_item", "unknown_item", "unknown_map", "invalid_integer", "invalid_components", "component_conflict",
                         "invalid_profession", "invalid_trade_level", "invalid_multiplier"}.issubset({i["reason_code"] for i in last}))
        self.assertEqual({i["original_value"] for i in last if i["field"] == "reward"}, {"0 unknown_map"})
        self.assertFalse(any(i["reason_code"] == "unknown_item" and i["field"] == "reward" for i in self.issues()))

    def test_map_implicit_output_and_explicit_type_are_required(self) -> None:
        self.ids.remove("minecraft:filled_map")
        self.registry.write_text(json.dumps(sorted(self.ids)), encoding="utf-8")
        self.write_rows([{"type": "sell_map", "buy": "emerald + map", "reward": "woodland_explorer_map"},
                         {"buy": "emerald + map", "reward": "woodland_explorer_map"}])
        self.assertEqual(self.run_generator()["counts"]["skipped_rows"], 2)
        first = [i for i in self.issues() if i["csv_row"] == "2"]
        self.assertEqual([(i["field"], i["reason_code"]) for i in first], [("type", "unknown_item")])
        self.assertIn("minecraft:filled_map", first[0]["explanation"])
        self.assertTrue(any(i["csv_row"] == "3" and i["field"] == "reward" and i["reason_code"] == "unknown_item" for i in self.issues()))

    def test_map_dependency_is_lazy_single_load_and_not_required_by_other_types(self) -> None:
        self.maps.unlink()
        self.write_rows([{}, {"type": "sell_enchanted_book", "buy": "emerald", "reward": "#ignored"},
                         {"type": "sell_potion", "buy": "emerald + arrow", "reward": "tipped_arrow"},
                         {"type": "sell_dyed_armor", "reward": "example:dyed_widget"},
                         {"reward": "#wool"}, {**{key: "" for key in generator.TRADE_COLUMNS}, "type": "sell_map"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 5)
        self.assertEqual(summary["counts"]["ignored_rows"], 1)
        self.assertNotIn("sell_map_config", summary)
        self.write_maps()
        self.write_rows([{"type": "sell_map", "buy": "emerald + map", "reward": key}
                         for key in ("woodland_explorer_map", "ocean_explorer_map", "trial_explorer_map")])
        original = Path.read_text
        reads = []
        def counted(path, *args, **kwargs):
            if path == self.maps:
                reads.append(path)
            return original(path, *args, **kwargs)
        with patch.object(Path, "read_text", counted):
            self.assertEqual(self.run_generator()["counts"]["generated_trades"], 3)
        self.assertEqual(reads, [self.maps])

    def test_map_config_failures_are_friendly_and_preserve_existing_outputs(self) -> None:
        self.run_generator()
        before = self.snapshot()
        self.write_rows([{"type": "sell_map", "buy": "emerald + map", "reward": "woodland_explorer_map"}])
        valid = {"item": "minecraft:woodland_explorer_map", "structure_id": "on_woodland_explorer_maps", "name": "filled_map.mansion", "decoration": "mansion"}
        entries = [[], {}, None, [None], ["string"], [{}], [{**valid, "extra": "ignored?"}],
                   [{key: value for key, value in valid.items() if key != "name"}],
                   [valid, valid], [valid, {**valid, "item": "minecraft:other", "decoration": "#invalid"}],
                   *[[{**valid, key: value}] for key, value in (("item", "map"), ("item", "minecraft:Upper"),
                       ("structure_id", "#minecraft:tag"), ("structure_id", ""), ("decoration", ""),
                       ("decoration", "Minecraft:mansion"), ("name", None), ("name", 1), ("item", []), ("decoration", {}))]]
        for contents in ("", "broken", '[{"item":"one","item":"two"}]', *map(json.dumps, entries)):
            with self.subTest(contents=contents):
                self.maps.write_text(contents, encoding="utf-8")
                self.assert_fatal(self.cli(), before, "SELL_MAP_CONFIG_PATH")
        self.maps.write_bytes(b"\xff")
        self.assert_fatal(self.cli(), before, "UTF-8")
        self.maps.unlink()
        self.assert_fatal(self.cli(), before, "SELL_MAP_CONFIG_PATH")
        self.maps.mkdir()
        self.assert_fatal(self.cli(), before, "directory")
        self.maps.rmdir()
        self.write_maps()
        original = Path.read_text
        def unreadable(path, *args, **kwargs):
            if path == self.maps:
                raise PermissionError("access denied")
            return original(path, *args, **kwargs)
        with patch.object(Path, "read_text", unreadable):
            self.assert_fatal(self.cli(), before, "SELL_MAP_CONFIG_PATH")

    def test_map_config_is_protected_without_being_loaded(self) -> None:
        self.run_generator()
        before = self.snapshot()
        with self.assertRaisesRegex(generator.GenerationError, "input"):
            generator.generate(self.source, self.registry, self.output, self.reports, self.tags, self.output / "farmer.json")
        self.assertEqual(self.snapshot(), before)

    def test_map_regeneration_rolls_back_both_destinations_and_cleans_only_owned_files(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        self.run_generator()
        (self.output / "mason.json").write_text("manual", encoding="utf-8")
        (self.reports / "summary.txt.cvt_v1.bak").write_text("backup", encoding="utf-8")
        before = self.snapshot()
        self.write_rows([{"profession": "cartographer", "type": "sell_map", "buy": "10 emerald + map", "reward": "woodland_explorer_map"}])
        replace = os.replace
        for failed_path in (self.output / "cartographer.json", self.reports / "summary.txt"):
            def fail_commit(source, destination):
                if Path(destination) == failed_path and Path(source).parent.name != "original":
                    raise PermissionError("locked destination")
                return replace(source, destination)
            with self.subTest(path=failed_path), patch.object(generator.os, "replace", side_effect=fail_commit):
                with self.assertRaisesRegex(generator.GenerationError, "were restored"):
                    self.run_generator()
            self.assertEqual(self.snapshot(), before)
        self.run_generator()
        self.assertFalse((self.output / "farmer.json").exists())
        self.assertFalse((self.output / "cleric.json").exists())
        self.assertEqual((self.output / "mason.json").read_text(encoding="utf-8"), "manual")
        self.assertEqual((self.reports / "summary.txt.cvt_v1.bak").read_text(encoding="utf-8"), "backup")
        self.assertEqual(self.document("cartographer")["trades"]["novice"][0]["type"], "villagertradingplus:sell_map")

    def test_component_shorthand_recursive_values_and_quotes(self) -> None:
        text = (r'suspicious_stew_effects=[{id=minecraft:night_vision, duration=100}], '
                r'example:data={nested=[{}, [], -2, 1.25, 2e3, true, false, null], '
                r'number="100", boolean="true", empty="", "key,=[]"="text, [a]=b", '
                r'escaped="line\n\"quote\"\\", label="two words"}')
        result = generator.ComponentParser(text).parse()
        self.assertEqual(result["suspicious_stew_effects"], [{"id": "minecraft:night_vision", "duration": 100}])
        data = result["example:data"]
        self.assertEqual(data["nested"], [{}, [], -2, 1.25, 2000.0, True, False, None])
        self.assertEqual(data["number"], "100")
        self.assertEqual(data["boolean"], "true")
        self.assertEqual(data["key,=[]"], "text, [a]=b")
        self.assertEqual(data["escaped"], 'line\n"quote"\\')
        self.assertEqual(data["label"], "two words")
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_component_syntax_errors_are_reported_without_tracebacks(self) -> None:
        bad = [
            'x=', 'x=[', 'x={id=night_vision', 'x=[{id=night_vision duration=100}]',
            'x=[1,]', 'x={id=one,}', 'x=1,', 'x=1 x=2', 'x=1,x=2',
            'x={id=one,id=two}', 'x="unterminated', r'x="bad\q"',
            'x=two words', 'x=a=b', 'x=[1} ', 'x=1e9999', 'x=NaN',
            'x=-Infinity', '{x=1}', '(x=1)', '{"x":1}', 'x="\ud800"',
            'x=' + '[' * 1100 + '1' + ']' * 1100,
        ]
        for text in bad:
            with self.subTest(text=text[:100]):
                with self.assertRaises(generator.ComponentSyntaxError):
                    generator.ComponentParser(text).parse()
        self.write_rows([{"reward components": text} for text in bad if '\ud800' not in text])
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(len(self.issues()), len(bad) - 1)
        self.assertTrue(all(issue["reason_code"] == "invalid_components" for issue in self.issues()))

    def test_components_route_to_outputs_for_all_preserving_trade_shapes(self) -> None:
        self.write_rows([
            {"buy": "emerald", "reward": "coal"},
            {"buy": "coal", "reward": "emerald"},
            {"buy": "emerald + bowl", "reward": "rabbit_stew"},
            {"buy": "emerald", "reward": "#wool"},
            {"buy": "#wool", "reward": "emerald"},
            {"type": "sell_enchanted_tool", "buy": "14 emerald", "reward": "example:enchanted_widget"},
            {"type": "sell_dyed_armor", "buy": "emerald", "reward": "example:dyed_widget"},
        ])
        with self.source.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.write_rows([{**row, "reward components": 'example:data={note="a,b", value=42}'} for row in rows])
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 7)
        for trade, destination in zip(self.document()["trades"]["novice"], ("reward", "reward", "sell", "sell", "reward", "sell", "sell")):
            self.assertEqual(trade[destination]["components"], {"example:data": {"note": "a,b", "value": 42}})
            for key in ("buy", "input_a", "input_b", "basePriceIn", "priceIn"):
                if key in trade:
                    self.assertNotIn("components", trade[key])
        before = self.snapshot()
        self.run_generator()
        self.assertEqual(self.snapshot(), before)

    def test_component_data_has_no_semantic_validation_or_inferred_defaults(self) -> None:
        cases = [
            {"reward": "3 suspicious_stew", "reward components": "suspicious_stew_effects=[{id=night_vision, duration=100}]"},
            {"reward": "suspicious_stew", "reward components": "suspicious_stew_effects=[{id=example:unknown}]"},
            {"reward": "ominous_bottle", "reward components": "ominous_bottle_amplifier=-99"},
            *[{"reward": item, "reward components": "unknown_component=null"} for item in (
                "potion", "splash_potion", "lingering_potion", "tipped_arrow", "enchanted_book", "filled_map", "coal")],
        ]
        self.write_rows(cases)
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], len(cases))
        trades = self.document()["trades"]["novice"]
        self.assertEqual(trades[0]["reward"]["count"], 3)
        self.assertEqual(trades[0]["reward"]["components"]["suspicious_stew_effects"][0]["id"], "night_vision")
        self.assertEqual(trades[1]["reward"]["components"], {"suspicious_stew_effects": [{"id": "example:unknown"}]})
        self.assertTrue(all(trade["type"] == "villagertradingplus:buy_item" for trade in trades))

    def test_components_do_not_bypass_item_tag_or_input_validation(self) -> None:
        self.write_tags({"minecraft:suspicious_stew": ["example:stews"],
                         "minecraft:air": ["example:bad"], "example:missing": ["example:bad"]})
        self.write_rows([
            {"reward": "#example:stews", "reward components": "suspicious_stew_effects=[{id=night_vision}]"},
            {"reward": "#example:stews"},
            {"buy": "#example:stews", "reward components": "x=1"},
            *[{"reward": item, "reward components": "x=1"} for item in ("#example:bad", "#example:absent", "air", "example:missing", "enchanted_fake")],
            {"buy": "potion", "reward components": "x=1"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(self.document()["trades"]["novice"][0]["sell"]["tag"], "example:stews")
        self.assertGreaterEqual(summary["issues_by_code"]["unsupported_feature"], 3)
        self.assertGreaterEqual(summary["issues_by_code"]["unknown_item"], 3)
        self.assertEqual(summary["issues_by_code"]["empty_item"], 2)

    def test_component_only_rows_are_partial_and_type_only_rows_are_scaffolds(self) -> None:
        scaffold = {key: "" for key in generator.TRADE_COLUMNS}
        self.write_rows([{**scaffold, "reward components": "x=1"},
                         {**scaffold, "type": "sell_potion"},
                         {"profession": "nitwit", "buy": "example:missing", "reward": "air", "max_uses": "0",
                          "reward components": "x=[", "price_multiplier": "NaN"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 2)
        self.assertEqual(summary["counts"]["ignored_rows"], 1)
        self.assertTrue({"invalid_profession", "unknown_item", "empty_item", "invalid_integer", "invalid_components", "invalid_multiplier"}.issubset(
            {issue["reason_code"] for issue in self.issues() if issue["csv_row"] == "4"}))

    def test_ominous_bottles_are_ordinary_items_in_both_directions(self) -> None:
        self.write_rows([{"profession": "cleric", "buy": "ominous_bottle", "reward": "2 emerald"},
                         {"profession": "cleric", "buy": "emerald", "reward": "ominous_bottle"}])
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 2)
        for trade in self.document("cleric")["trades"]["novice"]:
            self.assertEqual(trade["type"], "villagertradingplus:buy_item")
            self.assertNotIn("components", trade["buy"])
            self.assertNotIn("components", trade["reward"])

    def test_native_potions_schema_counts_settings_and_namespaces(self) -> None:
        self.write_rows([{"type": kind, "buy": buy, "reward": reward, "max_uses": "7", "villager_experience": "25", "price_multiplier": "0.4"}
                         for kind, buy, reward in (
                             ("sell_potion", "2 emerald + 4 arrow", "4 tipped_arrow"),
                             ("villagertradingplus:sell_potion", "example:coin + potion", "potion"),
                             ("sell_potion", "emerald + splash_potion", "lingering_potion"))])
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 3)
        first = self.document()["trades"]["novice"][0]
        self.assertEqual(first, {"type": "villagertradingplus:sell_potion", "priceIn": {"item": "minecraft:emerald", "count": 2},
                                 "convertible": {"item": "minecraft:arrow", "count": 4}, "sell": {"item": "minecraft:tipped_arrow", "count": 4},
                                 "max_uses": 7, "villager_experience": 25, "price_multiplier": 0.4})
        second = self.document()["trades"]["novice"][1]
        self.assertEqual(second["priceIn"], {"item": "example:coin", "count": 1})
        self.assertEqual(second["convertible"], {"item": "minecraft:potion", "count": 1})

    def test_native_potion_invalid_stacks_and_complete_diagnostics(self) -> None:
        changes = [
            {"buy": "emerald"}, {"buy": ""}, {"buy": "emerald +"},
            {"buy": "emerald + arrow + bowl"}, {"buy": "1-2 emerald + 0 arrow"},
            {"buy": "emerald + 2–4 arrow"}, {"buy": "emerald + #wool"},
            {"reward": "#wool"}, {"reward": "tipped_arrow + potion"},
            {"reward": "0 example:missing (effect=x)"},
            {"buy": "air + example:missing", "reward": "?", "max_uses": "0", "reward components": "x=["},
        ]
        self.write_rows([{"type": "sell_potion", "buy": "emerald + arrow", "reward": "tipped_arrow", **change} for change in changes])
        self.assertEqual(self.run_generator()["counts"]["skipped_rows"], len(changes))
        codes = {issue["reason_code"] for issue in self.issues() if issue["csv_row"] == str(len(changes) + 1)}
        self.assertTrue({"empty_item", "unknown_item", "malformed_item", "invalid_integer", "invalid_components", "component_conflict"}.issubset(codes))

    def test_native_factories_reject_components_but_book_reward_remains_ignored(self) -> None:
        self.write_rows([
            {"type": "sell_enchanted_book", "buy": "emerald", "reward": "? + #absent", "reward components": "x=1"},
            {"type": "sell_potion", "buy": "emerald + arrow", "reward": "tipped_arrow", "reward components": "x=1"},
            {"type": "sell_enchanted_book", "buy": "emerald", "reward": "? + #absent"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(summary["issues_by_code"], {"component_conflict": 2})

    def test_missing_component_header_preserves_outputs_and_reports_original_cell(self) -> None:
        # A JSON escape represents the newline inside the quoted value; the cell
        # itself also contains a real newline between assignments.
        text = 'custom_data={note="two lines\\nwith, commas"},\nx=1'
        self.write_rows([{"reward components": text}, {"reward components": "x=["}])
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 1)
        self.assertEqual(self.issues()[0]["original_value"], "x=[")
        self.assertEqual(self.issues()[0]["csv_row"], "3")
        before = self.snapshot()
        with self.source.open(encoding="utf-8-sig", newline="") as handle:
            records = list(csv.reader(handle))
        index = records[0].index("reward components")
        with self.source.open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows([row[:index] + row[index + 1:] for row in records])
        self.assert_fatal(self.cli(), before, "missing required headers: reward components")

    def test_buy_item_mapping_in_both_exchange_directions(self) -> None:
        self.write_rows([{}, {"buy": "5 emerald", "reward": "example:coin"}])
        self.run_generator()
        document = self.document()
        self.assertEqual(set(document), {"profession", "trades"})
        self.assertEqual(document["profession"], "minecraft:farmer")
        self.assertEqual(tuple(document["trades"]), TIERS)
        first, second = document["trades"]["novice"]
        self.assertEqual(first, {
            "type": "villagertradingplus:buy_item",
            "buy": {"item": "minecraft:coal", "count": 8},
            "reward": {"item": "minecraft:emerald", "count": 1},
            "max_uses": 10, "villager_experience": 2, "price_multiplier": 0.2,
        })
        self.assertEqual(second["buy"], {"item": "minecraft:emerald", "count": 5})
        self.assertEqual(second["reward"], {"item": "example:coin", "count": 1})
        self.assertTrue(all(not document["trades"][tier] for tier in TIERS[1:]))

    def test_two_inputs_preserve_slots_and_explicit_stats(self) -> None:
        self.write_rows([{
            "profession": "minecraft:butcher", "trade_level": "3", "buy": "2 example:coin + 5 bowl",
            "reward": "5 rabbit_stew", "max_uses": "3", "villager_experience": "0", "price_multiplier": "0",
        }])
        self.run_generator()
        trade = self.document("butcher")["trades"]["journeyman"][0]
        self.assertEqual(trade, {
            "type": "villagertradingplus:multi_input",
            "input_a": {"item": "example:coin", "count": 2},
            "input_b": {"item": "minecraft:bowl", "count": 5},
            "sell": {"item": "minecraft:rabbit_stew", "count": 5},
            "max_uses": 3, "villager_experience": 0, "price_multiplier": 0.0,
        })

    def test_defaults_registered_special_names_and_no_stack_limit_inference(self) -> None:
        self.write_rows([
            {"buy": "coal", "reward": "white_wool"}, {"reward": "enchanted_golden_apple"},
            {"reward": "example:enchanted_widget"}, {"reward": "example:dyed_widget"},
            {"reward": "5 rabbit_stew"}, {"reward": "64 oak_boat"},
        ])
        summary = self.run_generator()
        trades = self.document()["trades"]["novice"]
        self.assertEqual(summary["counts"]["generated_trades"], 6)
        self.assertEqual(trades[0]["buy"]["count"], 1)
        self.assertEqual(trades[-2]["reward"]["count"], 5)
        self.assertEqual(trades[-1]["reward"]["count"], 64)
        self.assertEqual(self.issues(), [])

    def test_native_equipment_schema_defaults_settings_and_order(self) -> None:
        self.ids.add("minecraft:diamond_leggings")
        self.registry.write_text(json.dumps(sorted(self.ids)), encoding="utf-8")
        self.write_rows([
            {"type": "sell_enchanted_tool", "buy": "14 emerald", "reward": "diamond_leggings",
             "max_uses": "3", "villager_experience": "30", "price_multiplier": "0.15"},
            {},
            {"type": "villagertradingplus:sell_enchanted_tool", "buy": "example:coin", "reward": "example:enchanted_widget"},
        ])
        self.run_generator()
        first, ordinary, modded = self.document()["trades"]["novice"]
        self.assertEqual(first, {
            "type": "villagertradingplus:sell_enchanted_tool",
            "basePriceIn": {"item": "minecraft:emerald", "count": 14},
            "sell": {"item": "minecraft:diamond_leggings", "count": 1},
            "max_uses": 3, "villager_experience": 30, "price_multiplier": 0.15,
        })
        self.assertEqual(ordinary["type"], "villagertradingplus:buy_item")
        self.assertEqual(modded["basePriceIn"], {"item": "example:coin", "count": 1})
        self.assertEqual(modded["sell"], {"item": "example:enchanted_widget", "count": 1})

    def test_tagged_sales_and_purchases_schema_defaults_and_determinism(self) -> None:
        self.write_tags({"minecraft:white_wool": ["minecraft:wool", "minecraft:wool"],
                         "minecraft:oak_boat": ["minecraft:boats"], "example:coin": []})
        self.write_rows([
            {"buy": "emerald", "reward": "9 #minecraft:wool"},
            {"buy": "#boats", "reward": "2 example:coin", "max_uses": "4", "villager_experience": "9", "price_multiplier": "0.1"},
            {"buy": "emerald", "reward": "9 #wool"}, {},
        ])
        summary = self.run_generator()
        first, second, duplicate, ordinary = self.document()["trades"]["novice"]
        self.assertEqual(first, {
            "type": "villagertradingplus:sell_tagged_item", "priceIn": {"item": "minecraft:emerald", "count": 1},
            "sell": {"tag": "minecraft:wool", "count": 9},
            "max_uses": 10, "villager_experience": 2, "price_multiplier": 0.2,
        })
        self.assertEqual(second, {
            "type": "villagertradingplus:buy_tagged_item", "buy": {"tag": "minecraft:boats", "count": 1},
            "reward": {"item": "example:coin", "count": 2},
            "max_uses": 4, "villager_experience": 9, "price_multiplier": 0.1,
        })
        self.assertEqual(first, duplicate)
        self.assertEqual(ordinary["type"], "villagertradingplus:buy_item")
        self.assertEqual(summary["item_tags"], str(self.tags.resolve()))
        self.assertIn(f"item tags: {self.tags.resolve()}", (self.reports / "summary.txt").read_text(encoding="utf-8"))
        before = self.snapshot()
        self.run_generator()
        self.assertEqual(self.snapshot(), before)

    def test_tag_members_are_validated_without_filtering_or_global_rejection(self) -> None:
        self.write_tags({
            "minecraft:white_wool": ["example:valid", "example:bad"],
            "example:missing": ["example:bad"], "minecraft:air": ["example:bad"],
            "minecraft:potion": ["example:bad"], "minecraft:enchanted_book": ["example:bad"],
            "example:unrelated_missing": ["example:unreferenced"],
        })
        self.write_rows([{"reward": "#example:bad"}, {"reward": "#example:valid"}, {"reward": "#example:empty"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(summary["counts"]["skipped_rows"], 2)
        first = [i for i in self.issues() if i["csv_row"] == "2"]
        self.assertEqual(Counter(i["reason_code"] for i in first), {"unknown_item": 1, "empty_item": 1, "unsupported_feature": 2})
        self.assertEqual(summary["issues_by_code"]["unknown_or_empty_tag"], 1)
        self.assertEqual(self.document()["trades"]["novice"][0]["sell"], {"tag": "example:valid", "count": 1})

    def test_tagged_quantities_ranges_annotations_and_malformed_syntax(self) -> None:
        expressions = ["0 #wool", "2147483648 #wool", "-2 #wool", "1.5 #wool", "2-4 #wool",
                       "4\u20132 #wool", "#", "##wool", "#Minecraft:wool", "#wool (any)", "9#missing"]
        self.write_rows([{"reward": expression} for expression in expressions]
                        + [{"reward": "2147483647 #wool"}, {"buy": "4 #boats"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(expressions))
        trades = self.document()["trades"]["novice"]
        self.assertEqual(trades[0]["sell"]["count"], 2147483647)
        self.assertEqual(trades[1]["buy"]["count"], 4)
        for code in ("invalid_integer", "malformed_item", "unsupported_range", "reversed_range", "unsupported_annotation"):
            self.assertIn(code, summary["issues_by_code"])

    def test_two_sided_tags_multi_input_and_multiple_outputs_are_rejected(self) -> None:
        self.write_rows([
            {"buy": "#boats", "reward": "#wool"},
            {"buy": "coal + emerald", "reward": "#wool"},
            {"buy": "#boats + example:missing", "reward": "emerald"},
            {"buy": "#boats", "reward": "white_wool + example:missing"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 4)
        self.assertEqual(summary["issues_by_code"], {"two_sided_tags": 1, "too_many_inputs": 2, "multiple_outputs": 1, "unknown_item": 2})

    def test_explicit_types_do_not_infer_tags_and_ignored_book_reward_stays_ignored(self) -> None:
        self.tags.unlink()
        self.write_rows([
            {"type": "sell_enchanted_tool", "buy": "#boats"},
            {"type": "sell_enchanted_tool", "reward": "#wool"},
            {"type": "sell_enchanted_book", "buy": "#wool", "reward": "#missing"},
            {"type": "sell_enchanted_book", "buy": "emerald", "reward": "#missing + #also_missing"},
            {"type": "sell_tagged_item", "reward": "#wool"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(summary["counts"]["skipped_rows"], 4)
        self.assertNotIn("item_tags", summary)
        self.assertIn("unsupported_tag", summary["issues_by_code"])
        self.assertIn("unsupported_type", summary["issues_by_code"])

    def test_random_dyed_equipment_schema_dyeability_and_modded_items(self) -> None:
        self.ids.add("minecraft:leather_leggings")
        self.registry.write_text(json.dumps(sorted(self.ids)), encoding="utf-8")
        self.write_tags({"minecraft:leather_leggings": ["minecraft:dyeable"], "example:dyed_widget": ["minecraft:dyeable"]})
        self.write_rows([
            {"type": "sell_dyed_armor", "buy": "4 emerald", "reward": "leather_leggings"},
            {"type": "villagertradingplus:sell_dyed_armor", "buy": "example:coin", "reward": "5 example:dyed_widget",
             "max_uses": "3", "villager_experience": "20", "price_multiplier": "0.15"},
            {"type": "sell_dyed_armor", "reward": "coal"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 2)
        first, second = self.document()["trades"]["novice"]
        self.assertEqual(first["type"], "villagertradingplus:sell_dyed_armor")
        self.assertEqual(first["priceIn"], {"item": "minecraft:emerald", "count": 4})
        self.assertEqual(first["sell"], {"item": "minecraft:leather_leggings", "count": 1})
        self.assertEqual(second, {
            "type": "villagertradingplus:sell_dyed_armor", "priceIn": {"item": "example:coin", "count": 1},
            "sell": {"item": "example:dyed_widget", "count": 5},
            "max_uses": 3, "villager_experience": 20, "price_multiplier": 0.15,
        })
        self.assertEqual(summary["issues_by_code"], {"not_dyeable": 1})
        self.assertNotIn("color", json.dumps(self.document()))

    def test_dyed_invalid_fields_and_no_name_repair(self) -> None:
        self.write_rows([{"type": "sell_dyed_armor", **change} for change in (
            {"buy": ""}, {"buy": "2-4 emerald"}, {"reward": "dyed_leather_pants"},
            {"reward": "leather_tunic"}, {"reward": "#wool"}, {"buy": "#boats"},
            {"buy": "emerald + coal", "reward": "example:dyed_widget"},
            {"reward": "example:dyed_widget + coal"}, {"reward": "example:dyed_widget (color=red)"},
            {"reward": "? example:missing", "max_uses": "0"},
        )])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 10)
        for code in ("missing_item", "unsupported_range", "unknown_item", "not_dyeable", "unsupported_tag",
                     "too_many_inputs", "multiple_outputs", "unsupported_annotation", "invalid_integer", "malformed_item"):
            self.assertIn(code, summary["issues_by_code"])

    def test_tag_dependency_is_conditional_and_not_loaded_for_scaffolds(self) -> None:
        self.tags.write_text("invalid JSON", encoding="utf-8")
        self.write_rows([{}, {"type": "sell_enchanted_tool", "reward": "example:enchanted_widget"},
                         {"type": "sell_enchanted_book", "buy": "emerald", "reward": "#ignored"},
                         {**{key: "" for key in generator.TRADE_COLUMNS}, "type": "sell_dyed_armor"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 3)
        self.assertEqual(summary["counts"]["ignored_rows"], 1)
        self.assertNotIn("item_tags", summary)
        self.tags.unlink()
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 3)

    def test_tag_dependency_failures_are_friendly_and_preserve_outputs(self) -> None:
        self.run_generator()
        before = self.snapshot()
        for feature in ({"reward": "#wool"}, {"type": "sell_dyed_armor", "reward": "example:dyed_widget"}):
            self.write_rows([feature])
            cases = ("", "broken", "{}", "[]", "null", '{"coal": []}', '{"minecraft:coal": "tag"}',
                     '{"minecraft:coal": [null]}', '{"minecraft:coal": ["#minecraft:wool"]}',
                     '{"minecraft:coal": ["wool"]}', '{"minecraft:coal": [3]}')
            for contents in cases:
                with self.subTest(feature=feature, contents=contents):
                    self.tags.write_text(contents, encoding="utf-8")
                    self.assert_fatal(self.cli(), before, "ITEM_TAGS_PATH")
            self.tags.write_bytes(b"\xff")
            self.assert_fatal(self.cli(), before, "UTF-8")
            self.tags.unlink()
            self.assert_fatal(self.cli(), before, "ITEM_TAGS_PATH")
            self.tags.mkdir()
            self.assert_fatal(self.cli(), before, "directory")
            self.tags.rmdir()
        self.write_tags({"minecraft:white_wool": ["minecraft:wool"]})
        self.write_rows([{"reward": "#wool"}])
        original = Path.read_text
        def unreadable(path, *args, **kwargs):
            if path == self.tags:
                raise PermissionError("access denied")
            return original(path, *args, **kwargs)
        with patch.object(Path, "read_text", unreadable):
            self.assert_fatal(self.cli(), before, "ITEM_TAGS_PATH")

    def test_tag_snapshot_empty_lists_deduplication_and_single_load(self) -> None:
        self.write_tags({"minecraft:white_wool": ["minecraft:wool", "minecraft:wool"], "example:unknown": []})
        tags = generator.ItemTags(self.tags)
        with patch.object(generator, "read_dependency", wraps=generator.read_dependency) as read:
            self.assertEqual(tags.members("minecraft:wool"), {"minecraft:white_wool"})
            self.assertEqual(tags.members("missing:tag"), set())
            read.assert_called_once()
        self.write_tags({"minecraft:coal": []})
        self.write_rows([{"reward": "#wool"}])
        self.assertEqual(self.run_generator()["issues_by_code"], {"unknown_or_empty_tag": 1})

    def test_tag_export_is_protected_even_when_not_loaded(self) -> None:
        self.run_generator()
        original = (self.output / "farmer.json").read_bytes()
        with patch.object(generator, "ITEM_TAGS_PATH", self.output / "farmer.json"):
            # The CLI patches its fixture dependency; call the public API to use the declaration here.
            with self.assertRaisesRegex(generator.GenerationError, "replace an input"):
                generator.generate(self.source, self.registry, self.output, self.reports)
        self.assertEqual((self.output / "farmer.json").read_bytes(), original)

    def test_native_equipment_trusts_vtp_and_preserves_counts(self) -> None:
        self.write_rows([{"type": "sell_enchanted_tool", "buy": "2147483647 coal", "reward": "5 emerald"}])
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 1)
        trade = self.document()["trades"]["novice"][0]
        self.assertEqual(trade["basePriceIn"]["count"], 2147483647)
        self.assertEqual(trade["sell"], {"item": "minecraft:emerald", "count": 5})

    def test_native_equipment_bad_costs_outputs_and_multiple_diagnostics(self) -> None:
        changes = [
            {"buy": ""}, {"buy": "17-34 emerald"}, {"buy": "8\u201322 emerald"},
            {"buy": "emerald + example:missing"}, {"reward": "coal + example:missing"},
            {"reward": "enchanted_diamond_leggings"}, {"reward": "air"},
            {"buy": "0 example:missing", "reward": "? example:absent", "max_uses": "0"},
            {"reward": "coal (enchantment=fortune)"},
        ]
        self.write_rows([{"type": "sell_enchanted_tool", **change} for change in changes])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(changes))
        codes = summary["issues_by_code"]
        for code in ("missing_item", "unsupported_range", "too_many_inputs", "multiple_outputs",
                     "unknown_item", "empty_item", "invalid_integer", "malformed_item", "unsupported_annotation"):
            self.assertIn(code, codes)
        row = [issue for issue in self.issues() if issue["csv_row"] == "9"]
        self.assertEqual({issue["field"] for issue in row}, {"buy", "reward", "max_uses"})
        self.assertEqual(sum(issue["reason_code"] == "unknown_item" for issue in row), 2)

    def test_native_book_currencies_reward_ignored_and_settings(self) -> None:
        self.write_rows([
            {"type": "sell_enchanted_book", "buy": "emerald", "reward": ""},
            {"type": "villagertradingplus:sell_enchanted_book", "buy": " minecraft:emerald ",
             "reward": "? unknown:item + 5-64 potion (effect=bad)", "trade_level": "5",
             "max_uses": "1", "villager_experience": "25", "price_multiplier": "0.2"},
            {"type": "sell_enchanted_book", "buy": "example:coin", "reward": "enchanted_diamond_helmet"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 3)
        novice = self.document()["trades"]["novice"]
        self.assertEqual(novice[0], {
            "type": "villagertradingplus:sell_enchanted_book", "currency": {"item": "minecraft:emerald"},
            "max_uses": 10, "villager_experience": 2, "price_multiplier": 0.2,
        })
        self.assertEqual(novice[1]["currency"], {"item": "example:coin"})
        self.assertEqual(self.document()["trades"]["master"][0]["villager_experience"], 25)
        self.assertEqual(self.issues(), [])

    def test_native_book_invalid_currency_grammar_ids_and_independent_issues(self) -> None:
        currencies = ("", "example:missing", "air", "1 emerald", "0 emerald", "5-64 emerald",
                      "5\u201364 emerald", "emerald + book", "emerald (any)", "? example:missing", "Emerald")
        self.write_rows([{"type": "sell_enchanted_book", "buy": value, "reward": "? bad_reward"} for value in currencies])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(currencies))
        self.assertFalse(self.output.exists())
        issues = self.issues()
        self.assertTrue(all(issue["field"] == "buy" for issue in issues))
        for code in ("missing_item", "unknown_item", "empty_item", "invalid_currency", "invalid_integer",
                     "unsupported_range", "unsupported_annotation", "malformed_item"):
            self.assertIn(code, summary["issues_by_code"])
        unknown = [issue for issue in issues if issue["csv_row"] == "11"]
        self.assertTrue({"invalid_currency", "unknown_item"}.issubset({issue["reason_code"] for issue in unknown}))

    def test_native_book_implicit_items_required_in_registry(self) -> None:
        self.registry.write_text(json.dumps(["example:coin"]), encoding="utf-8")
        self.write_rows([{"type": "sell_enchanted_book", "buy": "example:coin", "reward": "ignored"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 1)
        self.assertEqual(summary["issues_by_code"], {"unknown_item": 2})
        self.assertTrue(all(issue["field"] == "type" for issue in self.issues()))
        self.assertTrue(any("minecraft:book" in issue["explanation"] for issue in self.issues()))
        self.assertTrue(any("minecraft:enchanted_book" in issue["explanation"] for issue in self.issues()))

    def test_native_book_common_validation_and_record_widths(self) -> None:
        self.write_rows([{"type": "sell_enchanted_book", "buy": "emerald", "reward": "ignored",
                          "profession": "nitwit", "trade_level": "6", "max_uses": "0",
                          "villager_experience": "-1", "price_multiplier": "NaN"}])
        with self.source.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["librarian", "1", "emerald", "ignored", "sell_enchanted_book", "1", "2", "0.2"])
            writer.writerow(["librarian", "1", "emerald", "ignored", "sell_enchanted_book", "1", "2", "0.2", "", "no", "extra"])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 3)
        first = [issue for issue in self.issues() if issue["csv_row"] == "2"]
        self.assertEqual({issue["field"] for issue in first}, {
            "profession", "trade_level", "max_uses", "villager_experience", "price_multiplier",
        })
        self.assertEqual(summary["issues_by_code"]["column_count"], 2)

    def test_explicit_types_only_and_type_only_scaffolds(self) -> None:
        self.write_rows([
            {"reward": "enchanted_book"}, {"reward": "enchanted_diamond_helmet"},
            *[{"type": kind, "reward": "example:missing"} for kind in (
                "sell_specific_enchanted_book", "sell_item", "villagersplus:sell_enchanted_tool", "villagertradingplus:")],
            *[{**{key: "" for key in generator.TRADE_COLUMNS}, "type": kind}
              for kind in ("sell_enchanted_tool", "sell_enchanted_book", "unknown")],
            {},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(summary["counts"]["skipped_rows"], 6)
        self.assertEqual(summary["counts"]["ignored_rows"], 3)
        self.assertEqual(summary["issues_by_code"]["unsupported_type"], 4)
        self.assertEqual(summary["issues_by_code"]["unknown_item"], 5)

    def test_missing_type_header_is_fatal_before_output_changes(self) -> None:
        self.run_generator()
        before = self.snapshot()
        with self.source.open(encoding="utf-8-sig", newline="") as handle:
            records = list(csv.reader(handle))
        index = records[0].index("type")
        with self.source.open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows([row[:index] + row[index + 1:] for row in records])
        self.assert_fatal(self.cli(), before, "missing required headers: type")

    def test_prior_ownership_is_reused_without_migration(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        self.run_generator()
        path = self.reports / "summary.txt"
        path.write_text(path.read_text(encoding="utf-8").replace(f"generator version: {generator.VERSION}", "generator version: 1.0"), encoding="utf-8")
        self.write_rows([{"type": "sell_enchanted_book", "buy": "emerald", "reward": "ignored"}])
        self.run_generator()
        self.assertIn(f"generator version: {generator.VERSION}", path.read_text(encoding="utf-8"))
        self.assertIn("ownership format: vtp-v1", path.read_text(encoding="utf-8"))
        self.assertFalse((self.output / "cleric.json").exists())
        self.assertEqual(self.document()["trades"]["novice"][0]["type"], "villagertradingplus:sell_enchanted_book")

    def test_header_order_whitespace_bom_and_ignored_metadata(self) -> None:
        self.write_rows([{}, {"Completed": "yes"}], encoding="utf-8")
        with self.source.open(encoding="utf-8", newline="") as handle:
            records = list(csv.reader(handle))
        records = [list(reversed(record)) for record in records]
        records[0] = [f" {name} " for name in records[0]]
        with self.source.open("w", encoding="utf-8-sig", newline="") as handle:
            csv.writer(handle).writerows(records)
        self.assertEqual(self.run_generator()["counts"]["generated_trades"], 2)

    def test_scaffolds_duplicates_order_and_all_five_tiers(self) -> None:
        scaffold = {name: "" for name in HEADERS[2:-1]}
        self.write_rows([{}, scaffold, {"trade_level": "5"}, {}, {"buy": "2 coal"}])
        with self.source.open("a", encoding="utf-8", newline="") as handle:
            handle.write("\n")
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["ignored_rows"], 2)
        document = self.document()
        novice = document["trades"]["novice"]
        self.assertEqual(novice[0], novice[1])
        self.assertEqual(novice[2]["buy"]["count"], 2)
        self.assertEqual(len(document["trades"]["master"]), 1)

    def test_ranges_are_reported_without_randomization_or_base_price_inference(self) -> None:
        self.write_rows([
            {"buy": "17-34 emerald"}, {"buy": "8\u201322 emerald"},
            {"buy": "5 - 5 emerald"}, {"reward": "2-4 coal"}, {"buy": "4-2 coal"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 5)
        self.assertEqual(summary["issues_by_code"]["unsupported_range"], 5)
        self.assertEqual(summary["issues_by_code"]["reversed_range"], 1)
        self.assertFalse(self.output.exists())

    def test_unknown_names_and_placeholders_collect_independent_issues(self) -> None:
        self.write_rows([{
            "trade_level": "9", "buy": "? example:missing", "reward": "12 raw_cod",
            "max_uses": "0", "villager_experience": "-1", "price_multiplier": "NaN",
        }, {"buy": "empty_map"}, {}])
        summary = self.run_generator()
        first = [issue for issue in self.issues() if issue["csv_row"] == "2"]
        self.assertEqual(len(first), 7)
        self.assertEqual({issue["field"] for issue in first}, {
            "trade_level", "buy", "reward", "max_uses", "villager_experience", "price_multiplier",
        })
        self.assertTrue(any("minecraft:raw_cod" in issue["explanation"] for issue in first))
        self.assertTrue(any("minecraft:empty_map" in issue["explanation"] for issue in self.issues()))
        self.assertEqual(summary["counts"]["generated_trades"], 1)

    def test_deferred_features_and_annotations_never_become_plain_items(self) -> None:
        entries = [
            "enchanted_diamond_helmet", "enchanted_book", "dyed_leather_pants",
            "3 suspicious_stew (night_vision)", "3 suspicious_stew (effect=night_vision;duration=100t)",
            "suspicious_stew", "potion", "splash_potion", "lingering_potion", "tipped_arrow",
            "woodland_explorer_map", "filled_map", "4 dye (2x2 pair_pack)", "wool (any_color)",
        ]
        self.write_rows([{"reward": item} for item in entries] + [{"buy": "4 boat (one_of 5 types)"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(entries) + 1)
        for row in range(2, len(entries) + 3):
            self.assertTrue(any(issue["csv_row"] == str(row) and issue["reason_code"].startswith("unsupported_") for issue in self.issues()))

    def test_numeric_bounds_and_malformed_quantities(self) -> None:
        cases = [
            {"buy": "0 coal"}, {"buy": "-2 coal"}, {"buy": "1.5 coal"}, {"buy": "2147483648 coal"},
            {"buy": "9" * 5000 + " coal"}, {"buy": "? coal"}, {"reward": "air"}, {"buy": ""},
            {"profession": "nitwit"}, {"profession": "Farmer"}, {"profession": "example:farmer"},
            {"trade_level": "0"}, {"trade_level": "6"}, {"trade_level": "1.5"}, {"max_uses": ""},
            {"max_uses": "2147483648"}, {"villager_experience": "-1"}, {"villager_experience": "2147483648"},
            *[{"price_multiplier": number} for number in ("NaN", "inf", "-0.1", "1e309", "1e39", "1_0")],
        ]
        self.write_rows(cases + [{"buy": "2147483647 coal", "max_uses": "2147483647", "villager_experience": "0", "price_multiplier": "0"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(cases))
        self.assertEqual(self.document()["trades"]["novice"][0]["buy"]["count"], 2147483647)

    def test_input_limits_and_multiple_outputs_preserve_other_diagnostics(self) -> None:
        self.write_rows([
            {"buy": "coal + emerald + example:missing"}, {"buy": "coal +"},
            {"reward": "emerald + example:missing"}, {"reward": "emerald + 6 raw_cod"},
        ])
        self.assertEqual(self.run_generator()["counts"]["skipped_rows"], 4)
        self.assertEqual(Counter(i["reason_code"] for i in self.issues())["multiple_outputs"], 2)
        self.assertTrue(any(i["csv_row"] == "2" and i["reason_code"] == "unknown_item" for i in self.issues()))

    def test_short_long_and_partial_rows(self) -> None:
        self.write_rows([{}, {"max_uses": ""}, {"buy": "", "reward": ""}])
        with self.source.open("a", encoding="utf-8", newline="") as handle:
            handle.write("farmer,1\nfarmer,1,coal,emerald,,10,2,0.2,,no,extra\n")
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(summary["counts"]["skipped_rows"], 4)
        self.assertEqual(summary["issues_by_code"]["column_count"], 2)

    def test_multiline_cells_keep_logical_report_row_numbers_and_original_values(self) -> None:
        self.write_rows([{"reward": "?\nexample:missing"}, {"reward": "raw_cod"}])
        self.run_generator()
        issues = self.issues()
        self.assertEqual({i["csv_row"] for i in issues}, {"2", "3"})
        self.assertTrue(any(i["original_value"] == "?\nexample:missing" for i in issues))

    def test_text_summary_and_report_accounting(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}, {"reward": "?"}])
        summary = self.run_generator()
        text = (self.reports / "summary.txt").read_text(encoding="utf-8")
        self.assertIn("ownership format: vtp-v1\n", text)
        self.assertIn("target mod: VillagersTradingPlus\n", text)
        self.assertIn("vtp source commit: eb1913f721dd9c0b7f349098d71f342ed164d6f8\n", text)
        self.assertIn("total rows: 3\ngenerated trades: 2\nskipped rows: 1\nignored rows: 0\n", text)
        self.assertIn("\ntrades by profession:\n  minecraft:cleric: 1\n  minecraft:farmer: 1\n", text)
        self.assertNotIn("max trades per level:", text)
        self.assertFalse((self.reports / "summary.json").exists())
        self.assertTrue((self.reports / "skipped_rows.csv").read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertEqual(summary["generated_files"], ["cleric.json", "farmer.json", "skipped_rows.csv", "summary.txt"])

    def test_no_pack_metadata_or_extra_package(self) -> None:
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({p.name for p in self.output.iterdir()}, {"farmer.json"})
        self.assertEqual({p.name for p in self.reports.iterdir()}, {"summary.txt", "skipped_rows.csv"})
        self.assertEqual(list(self.root.rglob("pack.mcmeta")), [])
        self.assertEqual(list(self.root.rglob("*.zip")), [])
        self.assertIn("Generated 1 trades", result.stdout)

    def test_cli_status_and_removed_options(self) -> None:
        self.write_rows([{"reward": "?"}])
        self.assertEqual(self.cli().returncode, 0)
        before = self.snapshot()
        for option in ("--max-trades", "--item-ids", "--item-tags", "--output-dir", "--report-dir"):
            with self.subTest(option=option):
                result = self.cli(option, "unused")
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"unrecognized arguments: {option}", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.snapshot(), before)

    def test_required_csv_and_missing_default_registry(self) -> None:
        result = subprocess.run([sys.executable, "-B", generator.__file__], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--csv", result.stderr)
        stderr = io.StringIO()
        with patch.object(generator, "ITEM_IDS_PATH", self.root / "missing.json"), contextlib.redirect_stderr(stderr):
            self.assertEqual(generator.main(["--csv", str(self.source)]), 1)
        self.assertIn("ITEM_IDS_PATH", stderr.getvalue())
        self.assertIn("missing.json", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        self.assertFalse(self.output.exists())
        self.assertFalse(self.reports.exists())

    def test_missing_inputs_and_registry_shapes_preserve_outputs(self) -> None:
        self.run_generator()
        before = self.snapshot()
        self.assert_fatal(self.cli("--csv", str(self.root / "absent")), before, "--csv")
        self.assert_fatal(self.cli(item_ids=self.root / "absent"), before, "ITEM_IDS_PATH")
        for contents in ("", "broken", "[]", "{}", '["coal"]', '[" minecraft:coal"]', '[null]', '[1]', '[true]'):
            with self.subTest(contents=contents):
                self.registry.write_text(contents, encoding="utf-8")
                self.assert_fatal(self.cli(), before, "ITEM_IDS_PATH")
        self.registry.write_bytes(b"\xff")
        self.assert_fatal(self.cli(), before, "UTF-8")

    def test_csv_fatal_errors_and_legacy_headers_preserve_outputs(self) -> None:
        self.run_generator()
        before = self.snapshot()
        valid_header = ",".join(HEADERS)
        for contents in ("", "profession\nfarmer\n", valid_header + "\n", valid_header + ",buy\n",
                         valid_header + '\n"unterminated',
                         "profession,tradeLevel,request,offer,maxUses,tradeExp,priceMultiplier\nfarmer,1,coal,emerald,1,1,0.2\n"):
            with self.subTest(contents=contents):
                self.source.write_text(contents, encoding="utf-8")
                self.assert_fatal(self.cli(), before, str(self.source))
        self.source.write_bytes(b"\xff")
        self.assert_fatal(self.cli(), before, "UTF-8")

    def test_unreadable_dependencies_and_directory_inputs(self) -> None:
        with patch.object(Path, "read_text", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(generator.GenerationError, "ITEM_IDS_PATH"):
                self.run_generator()
        with patch.object(generator, "load_item_ids", return_value=self.ids), patch.object(Path, "read_text", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(generator.GenerationError, "--csv"):
                self.run_generator()
        with self.assertRaisesRegex(generator.GenerationError, "directory"):
            generator.load_item_ids(self.root)
        self.assertFalse(self.output.exists())

    def test_deterministic_regeneration_stale_cleanup_and_preserved_backups(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        self.run_generator()
        first = self.snapshot()
        self.run_generator()
        self.assertEqual(self.snapshot(), first)
        (self.output / "mason.json").write_text("manual", encoding="utf-8")
        (self.reports / "summary.txt.cvt_v1.bak").write_text("old report", encoding="utf-8")
        self.write_rows([{}])
        self.run_generator()
        self.assertFalse((self.output / "cleric.json").exists())
        self.assertEqual((self.output / "mason.json").read_text(), "manual")
        self.assertEqual((self.reports / "summary.txt.cvt_v1.bak").read_text(), "old report")
        self.write_rows([{key: "" for key in HEADERS[2:-1]}])
        self.run_generator()
        self.assertFalse((self.output / "farmer.json").exists())

    def test_unowned_output_collision_is_not_overwritten(self) -> None:
        self.output.mkdir(parents=True)
        (self.output / "farmer.json").write_text("manual", encoding="utf-8")
        self.assert_fatal(self.cli(), self.snapshot(), "not generator-owned")

    def test_invalid_ownership_and_changed_directories_are_rejected(self) -> None:
        self.run_generator()
        path = self.reports / "summary.txt"
        original = path.read_text(encoding="utf-8")
        for content in (
            "unrelated report", original.replace("  farmer.json", "  ../outside.json"),
            original.replace("  farmer.json", "  C:/outside.json"),
            original.replace("  farmer.json", "  farmer.json\n  farmer.json"),
            original.replace("  summary.txt\n", ""),
            original.replace("generated files:", "generated files:\ngenerated files:"),
            original.replace("  farmer.json", "farmer.json"),
            original.replace("ownership format: vtp-v1", "ownership format: cvt"),
        ):
            with self.subTest(content=content):
                path.write_text(content, encoding="utf-8")
                self.assert_fatal(self.cli(), self.snapshot(), "REPORT_DIR")
        path.write_text(original, encoding="utf-8")
        self.assert_fatal(self.cli(output_dir=self.root / "other"), self.snapshot(), "different output directories")

    def test_legacy_reports_require_archiving_without_migration(self) -> None:
        self.reports.mkdir()
        for name, text in (
            ("summary.txt", "generator: generate_villager_trades\ncvt source commit: old\n"),
            ("summary.json", json.dumps({"generator": "generate_villager_trades", "generated_files": ["farmer.json"]})),
        ):
            path = self.reports / name
            path.write_text(text, encoding="utf-8")
            self.assert_fatal(self.cli(), self.snapshot(), "Archive the old reports")
            path.unlink()

    def test_input_output_collision_and_non_directory_parent(self) -> None:
        self.source = self.reports / "skipped_rows.csv"
        self.write_rows([{}])
        original = self.source.read_bytes()
        self.assert_fatal(self.cli(), self.snapshot(), "replace an input")
        self.assertEqual(self.source.read_bytes(), original)
        self.output.parent.mkdir(parents=True)
        self.output.write_text("file", encoding="utf-8")
        self.assert_fatal(self.cli(), self.snapshot(), "not a directory")

    def test_windows_reparse_points_are_rejected_without_creating_a_link(self) -> None:
        self.output.mkdir(parents=True)
        lstat = Path.lstat
        output = self.output

        def marked_lstat(path):
            info = lstat(path)
            if path == output:
                class ReparseInfo:
                    st_mode = info.st_mode
                    st_file_attributes = 0x400
                return ReparseInfo()
            return info

        with patch.object(Path, "lstat", marked_lstat), patch.object(generator.stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400, create=True):
            with self.assertRaisesRegex(generator.GenerationError, "link or junction"):
                self.run_generator()
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertFalse(self.reports.exists())

    def test_output_preparation_and_report_staging_failures_preserve_files(self) -> None:
        self.run_generator()
        before = self.snapshot()
        with patch.object(generator.tempfile, "mkdtemp", side_effect=PermissionError("disk access denied")):
            with self.assertRaisesRegex(generator.GenerationError, "permissions"):
                self.run_generator()
        self.assertEqual(self.snapshot(), before)
        mkdtemp = tempfile.mkdtemp

        def fail_reports(*args, **kwargs):
            if Path(kwargs["dir"]) == self.reports:
                raise PermissionError("report disk access denied")
            return mkdtemp(*args, **kwargs)

        with patch.object(generator.tempfile, "mkdtemp", side_effect=fail_reports):
            with self.assertRaises(generator.GenerationError):
                self.run_generator()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(self.root.rglob(".vtp-write-*")), [])

    def test_commit_failure_restores_replaced_deleted_and_new_files(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        self.run_generator()
        before = self.snapshot()
        self.write_rows([{"buy": "2 coal"}, {"profession": "butcher"}])
        replace = os.replace

        def fail_summary(source, destination):
            if Path(destination).name == "summary.txt":
                raise PermissionError("summary is open")
            return replace(source, destination)

        with patch.object(generator.os, "replace", side_effect=fail_summary):
            with self.assertRaisesRegex(generator.GenerationError, "were restored"):
                self.run_generator()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(self.root.rglob(".vtp-write-*")), [])

    def test_failed_rollback_retains_backups_and_reports_recovery_location(self) -> None:
        self.run_generator()
        old_farmer = (self.output / "farmer.json").read_bytes()
        self.write_rows([{"buy": "2 coal"}])
        replace = os.replace

        def fail_commit_and_restore(source, destination):
            if Path(destination).name == "skipped_rows.csv" or Path(source).parent.name == "original":
                raise PermissionError("locked file")
            return replace(source, destination)

        with patch.object(generator.os, "replace", side_effect=fail_commit_and_restore):
            with self.assertRaisesRegex(generator.GenerationError, "Backups remain in"):
                self.run_generator()
        saved = list(self.root.rglob("original/farmer.json"))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].read_bytes(), old_farmer)

    def test_current_csv_schema_ids_rows_and_unchanged_inputs(self) -> None:
        source = updater.DEFAULT_DEST
        registry = generator.ITEM_IDS_PATH
        if not source.exists() or not registry.exists():
            self.skipTest("The current CSV and target-pack registry are external integration inputs.")
        original_csv, original_registry = source.read_bytes(), registry.read_bytes()
        dependencies = {path: path.read_bytes() for path in (generator.ITEM_TAGS_PATH, generator.SELL_MAP_CONFIG_PATH) if path.is_file()}
        self.output, self.reports = generator.OUTPUT_DIR, generator.REPORT_DIR
        header = next(csv.reader(io.StringIO(original_csv.decode("utf-8-sig"))))
        if "reward components" not in {name.strip() for name in header}:
            owned = generator.read_ownership(generator.OutputLayout(self.output, self.reports))
            before = {path: path.read_bytes() for path in owned}
            with self.assertRaisesRegex(generator.GenerationError, "missing required headers: reward components"):
                generator.generate(source)
            self.assertEqual({path: path.read_bytes() for path in owned}, before)
            self.assertEqual(source.read_bytes(), original_csv)
            self.assertEqual(registry.read_bytes(), original_registry)
            return
        summary = generator.generate(source)
        # The workshop CSV is intentionally editable (and now downloadable).
        # Fixed fixture tests above establish conversion behavior; this integration
        # test checks the current export's accounting rather than a historical total.
        counts = summary["counts"]
        self.assertEqual(counts["input_rows"], sum(counts[k] for k in ("generated_trades", "skipped_rows", "ignored_rows")))
        files = [self.output / name for name in summary["generated_files"] if name.endswith(".json")]
        self.assertEqual(counts["professions"], len(files))
        ids = set(json.loads(original_registry.decode("utf-8-sig")))
        kinds = Counter()
        for path in files:
            document = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(tuple(document["trades"]), TIERS)
            self.assertTrue(any(document["trades"].values()))
            for trades in document["trades"].values():
                for trade in trades:
                    kinds[trade["type"]] += 1
                    keys = {
                        "villagertradingplus:buy_item": ("buy", "reward"),
                        "villagertradingplus:multi_input": ("input_a", "input_b", "sell"),
                        "villagertradingplus:sell_enchanted_tool": ("basePriceIn", "sell"),
                        "villagertradingplus:sell_enchanted_book": ("currency",),
                        "villagertradingplus:sell_tagged_item": ("priceIn", "sell"),
                        "villagertradingplus:buy_tagged_item": ("buy", "reward"),
                        "villagertradingplus:sell_dyed_armor": ("priceIn", "sell"),
                        "villagertradingplus:sell_potion": ("priceIn", "convertible", "sell"),
                        "villagertradingplus:sell_map": ("priceIn", "buy"),
                    }[trade["type"]]
                    expected_fields = {"type", "max_uses", "villager_experience", "price_multiplier", *keys}
                    if trade["type"] == "villagertradingplus:sell_map":
                        metadata = {key: trade[key] for key in ("structure_id", "name", "decoration")}
                        expected_fields.update(metadata)
                        self.assertIn(metadata, generator.SellMapConfig(generator.SELL_MAP_CONFIG_PATH).load().values())
                        self.assertIn("minecraft:filled_map", ids)
                    self.assertEqual(set(trade), expected_fields)
                    for key in keys:
                        if "tag" in trade[key]:
                            self.assertEqual(set(trade[key]) - {"components"}, {"tag", "count"})
                            members = generator.ItemTags(generator.ITEM_TAGS_PATH).members(trade[key]["tag"])
                            self.assertTrue(members)
                            self.assertTrue(members.issubset(ids - {"minecraft:air"}))
                        else:
                            self.assertEqual(set(trade[key]) - {"components"}, {"item"} if key == "currency" else {"item", "count"})
                            self.assertIn(trade[key]["item"], ids)
                        if key != "currency":
                            self.assertGreater(trade[key]["count"], 0)
        self.assertTrue(set(kinds).issubset({"villagertradingplus:buy_item", "villagertradingplus:multi_input",
                                           "villagertradingplus:sell_enchanted_tool", "villagertradingplus:sell_enchanted_book",
                                           "villagertradingplus:sell_tagged_item", "villagertradingplus:buy_tagged_item",
                                           "villagertradingplus:sell_dyed_armor", "villagertradingplus:sell_potion", "villagertradingplus:sell_map"}))
        self.assertEqual(sum(kinds.values()), counts["generated_trades"])
        with source.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        issues = self.issues()
        self.assertEqual(counts["input_rows"], len(rows))
        self.assertEqual(counts["ignored_rows"], sum(not any(row[k].strip() for k in generator.TRADE_COLUMNS) for row in rows))
        self.assertEqual(len({issue["csv_row"] for issue in issues}), counts["skipped_rows"])
        self.assertEqual(len(issues), summary["counts"]["issues"])
        for issue in issues:
            row = rows[int(issue["csv_row"]) - 2]
            self.assertEqual(issue["profession"], row["profession"])
            self.assertEqual(issue["trade_level"], row["trade_level"])
            self.assertEqual(issue["original_value"], row[issue["field"]])
        owned_files = [*files, self.reports / generator.SUMMARY_FILENAME, self.reports / generator.ISSUES_FILENAME]
        first = {path: path.read_bytes() for path in owned_files}
        generator.generate(source)
        self.assertEqual({path: path.read_bytes() for path in owned_files}, first)
        self.assertEqual(source.read_bytes(), original_csv)
        self.assertEqual(registry.read_bytes(), original_registry)
        self.assertEqual({path: path.read_bytes() for path in dependencies}, dependencies)


if __name__ == "__main__":
    unittest.main()
