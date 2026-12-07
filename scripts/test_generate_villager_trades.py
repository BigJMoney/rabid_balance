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
    "villager_experience", "price_multiplier", "Completed",
)
TIERS = ("novice", "apprentice", "journeyman", "expert", "master")


class VillagersTradingPlusTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = self.root / "trades.csv"
        self.registry = self.root / "item_ids.json"
        self.output = self.root / "datapack/data/villagertradingplus/default_villager_trades"
        self.reports = self.root / "reports"
        self.ids = {
            "minecraft:coal", "minecraft:emerald", "minecraft:bowl", "minecraft:book",
            "minecraft:rabbit_stew", "minecraft:white_wool", "minecraft:enchanted_golden_apple",
            "minecraft:enchanted_book", "minecraft:suspicious_stew", "minecraft:filled_map",
            "minecraft:potion", "minecraft:splash_potion", "minecraft:lingering_potion",
            "minecraft:tipped_arrow", "minecraft:ominous_bottle", "minecraft:air", "minecraft:oak_boat",
            "example:coin", "example:enchanted_widget", "example:dyed_widget",
        }
        self.registry.write_text(json.dumps(sorted(self.ids)), encoding="utf-8-sig")
        self.write_rows([{}])

    def write_rows(self, changes: list[dict], headers=HEADERS, encoding="utf-8-sig") -> None:
        self.source.parent.mkdir(parents=True, exist_ok=True)
        with self.source.open("w", encoding=encoding, newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            for change in changes:
                row = dict(profession="farmer", trade_level="1", buy="8 coal", reward="emerald",
                           type="", max_uses="10", villager_experience="2", price_multiplier="0.2", Completed="no")
                row.update(change)
                writer.writerow(row)

    def run_generator(self) -> dict:
        return generator.generate(self.source, self.registry, self.output, self.reports)

    def cli(self, *arguments: str, item_ids=None, output_dir=None) -> subprocess.CompletedProcess:
        arguments = ["--csv", str(self.source), *arguments]
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(generator, "ITEM_IDS_PATH", item_ids or self.registry), \
                patch.object(generator, "OUTPUT_DIR", output_dir or self.output), \
                patch.object(generator, "REPORT_DIR", self.reports), \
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
            and path not in (self.source, self.registry)
        }

    def assert_fatal(self, result: subprocess.CompletedProcess, before: dict, text: str) -> None:
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(text, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.snapshot(), before)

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
            writer.writerow(["librarian", "1", "emerald", "ignored", "sell_enchanted_book", "1", "2", "0.2", "no", "extra"])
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

    def test_v1_ownership_is_reused_by_v2_without_migration(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        self.run_generator()
        path = self.reports / "summary.txt"
        path.write_text(path.read_text(encoding="utf-8").replace("generator version: 2.0", "generator version: 1.0"), encoding="utf-8")
        self.write_rows([{"type": "sell_enchanted_book", "buy": "emerald", "reward": "ignored"}])
        self.run_generator()
        self.assertIn("generator version: 2.0", path.read_text(encoding="utf-8"))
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
            "suspicious_stew", "potion", "splash_potion", "lingering_potion", "tipped_arrow", "ominous_bottle",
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
            handle.write("farmer,1\nfarmer,1,coal,emerald,,10,2,0.2,no,extra\n")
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
        for option in ("--max-trades", "--item-ids", "--output-dir", "--report-dir"):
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

    def test_links_in_output_ancestry_are_rejected(self) -> None:
        target = self.root / "actual"
        target.mkdir()
        link = self.root / "linked"
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("Creating filesystem links is not permitted on this host.")
        self.output = link / "trades"
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn("link or junction", result.stderr)
        self.assertEqual(list(target.iterdir()), [])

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
        self.output, self.reports = generator.OUTPUT_DIR, generator.REPORT_DIR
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
                    }[trade["type"]]
                    self.assertEqual(set(trade), {"type", "max_uses", "villager_experience", "price_multiplier", *keys})
                    for key in keys:
                        self.assertEqual(set(trade[key]), {"item"} if key == "currency" else {"item", "count"})
                        self.assertIn(trade[key]["item"], ids)
                        if key != "currency":
                            self.assertGreater(trade[key]["count"], 0)
        self.assertTrue(set(kinds).issubset({"villagertradingplus:buy_item", "villagertradingplus:multi_input",
                                           "villagertradingplus:sell_enchanted_tool", "villagertradingplus:sell_enchanted_book"}))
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


if __name__ == "__main__":
    unittest.main()
