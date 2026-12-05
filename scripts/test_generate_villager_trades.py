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
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_villager_trades as generator


class GenerateVillagerTradesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.source = self.root / "trades.csv"
        self.registry = self.root / "items.json"
        self.output = self.root / "config" / "custom_trades"
        self.reports = self.root / "docs" / "trade"
        self.legacy = self.reports / "generated"
        self.layout = generator.OutputLayout(self.output, self.reports)
        self.item_ids = {
            "minecraft:coal", "minecraft:emerald", "minecraft:book", "minecraft:bowl",
            "minecraft:diamond_helmet", "minecraft:enchanted_golden_apple",
            "minecraft:white_wool", "minecraft:enchanted_book", "minecraft:suspicious_stew",
            "minecraft:potion", "minecraft:splash_potion", "minecraft:lingering_potion",
            "minecraft:tipped_arrow", "minecraft:filled_map", "minecraft:air",
            "example:token", "example:enchanted_widget", "example:dyed_widget",
        }
        self.registry.write_text(json.dumps(sorted(self.item_ids)), encoding="utf-8-sig")
        self.write_rows([{}])

    def write_rows(self, changes: list[dict]) -> None:
        with self.source.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=(*generator.REQUIRED_COLUMNS, "Completed"))
            writer.writeheader()
            for change in changes:
                writer.writerow({
                    "profession": "farmer", "tradeLevel": "1", "request": "8 coal",
                    "offer": "1 emerald", "maxUses": "10", "tradeExp": "2",
                    "priceMultiplier": "0.5", "Completed": "\u2611", **change,
                })

    def run_generator(self, **kwargs) -> dict:
        return generator.generate(self.source, self.registry, self.output, report_dir=self.reports, **kwargs)

    def config(self, profession: str = "farmer") -> dict:
        path = self.output / f"{profession}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def issues(self) -> list[dict[str, str]]:
        with (self.reports / "skipped_rows.csv").open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def snapshot(self) -> dict[str, bytes]:
        return {
            f"{label}/{path.relative_to(root).as_posix()}": path.read_bytes()
            for label, root in (("configs", self.output), ("reports", self.reports))
            for path in root.rglob("*") if path.is_file()
        }

    def owned_paths(self, summary: dict) -> set[Path]:
        return {self.layout.destination(name) for name in summary["generated_files"]}

    def make_legacy_outputs(self, summary: dict, json_summary: bool = True) -> None:
        self.legacy.mkdir(parents=True, exist_ok=True)
        filenames = []
        for name in summary["generated_files"]:
            if name == generator.SUMMARY_FILENAME:
                continue
            relative = f"{generator.LEGACY_CONFIG_DIR}/{name}" if name in generator.CONFIG_FILENAMES else name
            destination = self.legacy / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(self.layout.destination(name), destination)
            filenames.append(relative)
        summary_name = generator.LEGACY_SUMMARY_FILENAME if json_summary else generator.SUMMARY_FILENAME
        filenames.append(summary_name)
        legacy = {
            **{key: value for key, value in summary.items() if key not in {"output_dir", "report_dir"}},
            "generated_files": filenames,
        }
        contents = json.dumps(legacy) if json_summary else (
            f"generator: {generator.GENERATOR_NAME}\ngenerator version: 1.0\n\ngenerated files:\n"
            + "".join(f"  {name}\n" for name in filenames)
        )
        (self.legacy / summary_name).write_text(contents, encoding="utf-8")
        (self.reports / generator.SUMMARY_FILENAME).unlink()

    def invoke(self, *extra: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(Path(generator.__file__)), "--csv", str(self.source),
             "--item-ids", str(self.registry), "--output-dir", str(self.output),
             "--report-dir", str(self.reports), *extra],
            capture_output=True, text=True,
        )

    def test_defaults_namespaces_and_explicit_ids(self) -> None:
        self.write_rows([
            {"profession": "minecraft:farmer", "request": "coal", "offer": "example:token", "Completed": "\u2610"},
            {"offer": "white_wool"}, {"offer": "enchanted_golden_apple"},
            {"offer": "example:enchanted_widget"}, {"offer": "example:dyed_widget"},
        ])
        summary = self.run_generator()
        config = self.config()
        self.assertEqual(config["profession"], "minecraft:farmer")
        self.assertTrue(config["removeOtherTrades"])
        self.assertEqual(config["maxTrades"], 2)
        self.assertEqual(config["trades"][0]["request"], {"itemKey": "minecraft:coal", "amount": 1})
        self.assertEqual(config["trades"][0]["offer"], {"itemKey": "example:token", "amount": 1})
        self.assertEqual(summary["counts"]["generated_trades"], 5)
        self.assertEqual(self.issues(), [])

    def test_ranges_are_inclusive_offsets_in_both_slots_and_output(self) -> None:
        self.write_rows([{
            "request": "17-34 emerald + 1\u20133 book", "offer": "2 \u2013 4 coal",
        }, {"request": "5-5 emerald"}])
        self.run_generator(max_trades=4)
        first, second = self.config()["trades"]
        self.assertEqual(first["request"], {"itemKey": "minecraft:emerald", "amount": 17, "amountRange": 17})
        self.assertEqual(first["additionalRequest"], {"itemKey": "minecraft:book", "amount": 1, "amountRange": 2})
        self.assertEqual(first["offer"], {"itemKey": "minecraft:coal", "amount": 2, "amountRange": 2})
        self.assertNotIn("amountRange", second["request"])
        self.assertEqual(self.config()["maxTrades"], 4)

    def test_text_summary_has_readable_totals_and_indented_sections(self) -> None:
        self.write_rows([{}, {}, {"profession": "cleric"}, {"offer": "?"}])
        summary = self.run_generator(max_trades=3)
        report = (self.reports / "summary.txt").read_text(encoding="utf-8")
        self.assertTrue(report.startswith("generator: generate_villager_trades\ngenerator version: 1.0\n"))
        self.assertIn(f"input csv: {self.source.resolve()}\n", report)
        self.assertIn(f"item registry: {self.registry.resolve()}\n", report)
        self.assertIn(f"trade config directory: {self.output.resolve()}\n", report)
        self.assertIn(f"reports directory: {self.reports.resolve()}\n", report)
        self.assertIn("max trades per level: 3\ntotal rows: 4\ngenerated trades: 3\nskipped rows: 1\nignored rows: 0\nprofessions: 2\ndiagnostics: 1\n", report)
        self.assertIn("\ntrades by profession:\n  minecraft:farmer: 2\n  minecraft:cleric: 1\n", report)
        self.assertIn("\nissues by code:\n  malformed_item: 1\n", report)
        self.assertIn("\ngenerated files:\n  cleric.json\n", report)
        self.assertEqual(generator.previous_outputs(self.layout).files, self.owned_paths(summary))
        self.assertNotIn("summary.json", summary["generated_files"])
        self.assertFalse((self.reports / "summary.json").exists())

    def test_cli_defaults_write_jsons_and_reports_directly_to_separate_directories(self) -> None:
        stdout = io.StringIO()
        with (
            patch.object(generator, "DEFAULT_OUTPUT_DIR", self.output),
            patch.object(generator, "DEFAULT_REPORT_DIR", self.reports),
            contextlib.redirect_stdout(stdout),
        ):
            result = generator.main(["--csv", str(self.source), "--item-ids", str(self.registry)])
        self.assertEqual(result, 0)
        self.assertEqual({path.name for path in self.output.iterdir()}, {"farmer.json"})
        self.assertEqual({path.name for path in self.reports.iterdir()}, {"skipped_rows.csv", "summary.txt"})
        self.assertFalse(self.legacy.exists())
        self.assertIn(f"Trade JSONs: {self.output}", stdout.getvalue())
        self.assertIn(f"Reports: {self.reports}", stdout.getvalue())

    def test_empty_scaffolds_are_ignored_and_duplicates_and_order_preserved(self) -> None:
        scaffold = {key: "" for key in generator.TRADE_COLUMNS}
        self.write_rows([{}, scaffold, {}, {"request": "2 coal"}])
        summary = self.run_generator()
        trades = self.config()["trades"]
        self.assertEqual(summary["counts"]["ignored_rows"], 1)
        self.assertEqual(summary["counts"]["generated_trades"], 3)
        self.assertEqual(trades[0], trades[1])
        self.assertEqual(trades[2]["request"]["amount"], 2)

    def test_unknown_names_are_not_repaired_and_all_issues_are_reported(self) -> None:
        self.write_rows([{
            "request": "? example:missing", "offer": "12 raw_cod", "tradeLevel": "9",
            "maxUses": "0", "tradeExp": "-1", "priceMultiplier": "NaN",
        }, {"request": "empty_map"}, {}])
        summary = self.run_generator()
        issues = self.issues()
        first_row = [issue for issue in issues if issue["csv_row"] == "2"]
        self.assertEqual(len(first_row), 7)
        self.assertEqual({issue["field"] for issue in first_row}, set(generator.TRADE_COLUMNS) | {"tradeLevel"})
        self.assertTrue(any("minecraft:raw_cod" in issue["explanation"] for issue in first_row))
        self.assertTrue(any("minecraft:empty_map" in issue["explanation"] for issue in issues))
        self.assertTrue(any(issue["original_value"] == "? example:missing" for issue in first_row))
        self.assertEqual(summary["counts"]["skipped_rows"], 2)
        self.assertEqual(summary["counts"]["generated_trades"], 1)

    def test_deferred_features_cannot_silently_become_plain_items(self) -> None:
        offers = [
            "1 enchanted_diamond_helmet", "1 enchanted_book", "1 dyed_leather_pants",
            "3 suspicious_stew (night_vision)",
            "3 suspicious_stew (effect=night_vision;duration=100t)",
            "1 suspicious_stew", "1 potion", "1 splash_potion", "1 lingering_potion",
            "4 tipped_arrow", "1 woodland_explorer_map", "1 filled_map",
            "5 terracotta (any_color)", "4 dye (2x2 pair_pack)",
        ]
        self.write_rows([{"offer": offer} for offer in offers] + [{"request": "4 boat (one_of 5 types)"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(offers) + 1)
        self.assertEqual(summary["counts"]["generated_trades"], 0)
        self.assertFalse(self.output.exists())
        self.assertTrue(all(
            any(issue["reason_code"].startswith("unsupported_") for issue in self.issues() if issue["csv_row"] == str(index))
            for index in range(2, len(offers) + 3)
        ))

    def test_invalid_quantities_professions_and_numeric_fields(self) -> None:
        cases = [
            {"request": "0 coal"}, {"request": "4-2 coal"}, {"request": "2147483648 coal"},
            {"request": "? coal"}, {"request": "-2 coal"}, {"request": "1.5 coal"},
            {"request": ""}, {"offer": "air"}, {"profession": "nitwit"},
            {"profession": "example:farmer"}, {"profession": "Farmer"},
            {"tradeLevel": "0"}, {"tradeLevel": "1.5"}, {"maxUses": ""},
            {"tradeExp": "nope"}, {"tradeExp": "2147483648"},
            {"priceMultiplier": "inf"}, {"priceMultiplier": "-0.1"},
            {"priceMultiplier": "1e309"}, {"priceMultiplier": "1e39"},
            {"priceMultiplier": "1_0"},
        ]
        self.write_rows(cases + [{"tradeExp": "0", "priceMultiplier": "0"}])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], len(cases))
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(self.config()["trades"][0]["tradeExp"], 0)

    def test_two_input_limit_and_multiple_outputs_do_not_hide_item_issues(self) -> None:
        self.write_rows([
            {"request": "coal + emerald + book"},
            {"offer": "emerald + example:missing"},
            {"request": "emerald +"},
            {"request": "6 cooked_cod", "offer": "1 emerald + 6 raw_cod"},
            {"request": "6 cooked_salmon", "offer": "1 emerald + 6 raw_salmon"},
        ])
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["skipped_rows"], 5)
        self.assertEqual(summary["issues_by_code"]["multiple_outputs"], 3)
        self.assertTrue(any(issue["reason_code"] == "unknown_item" and issue["csv_row"] == "3" for issue in self.issues()))

    def test_short_and_long_csv_records_are_skipped(self) -> None:
        with self.source.open("a", encoding="utf-8", newline="") as handle:
            handle.write("farmer,1\nfarmer,1,coal,emerald,10,2,0.5,yes,extra\n")
        summary = self.run_generator()
        self.assertEqual(summary["counts"]["generated_trades"], 1)
        self.assertEqual(summary["counts"]["skipped_rows"], 2)
        self.assertEqual(summary["issues_by_code"]["column_count"], 2)

    def test_missing_dependencies_have_friendly_cli_errors_and_preserve_outputs(self) -> None:
        self.run_generator()
        original = self.snapshot()
        for missing_option in ("--csv", "--item-ids"):
            with self.subTest(option=missing_option):
                result = self.invoke(missing_option, str(self.root / "not_here"))
                self.assertEqual(result.returncode, 1)
                self.assertIn("is missing", result.stderr)
                self.assertIn(missing_option, result.stderr)
                self.assertIn("not_here", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.snapshot(), original)

    def test_missing_default_registry_and_required_csv_argument(self) -> None:
        stderr = io.StringIO()
        with patch.object(generator, "DEFAULT_ITEM_IDS", self.root / "missing_default.json"), contextlib.redirect_stderr(stderr):
            result = generator.main(["--csv", str(self.source), "--output-dir", str(self.output), "--report-dir", str(self.reports)])
        self.assertEqual(result, 1)
        self.assertIn("missing_default.json", stderr.getvalue())
        self.assertIn("--item-ids", stderr.getvalue())
        self.assertFalse(self.output.exists())
        self.assertFalse(self.reports.exists())
        result = subprocess.run([sys.executable, generator.__file__], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--csv", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_registry_dependencies_preserve_outputs(self) -> None:
        self.run_generator()
        original = self.snapshot()
        for contents in ("", "{broken", "[]", "{}", '["coal"]', '[" minecraft:coal"]', '[null]', '[1]'):
            with self.subTest(contents=contents):
                self.registry.write_text(contents, encoding="utf-8")
                result = self.invoke()
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(self.registry), result.stderr)
                self.assertIn("--item-ids", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.snapshot(), original)
        self.registry.write_bytes(b"\xff")
        self.assertIn("UTF-8", self.invoke().stderr)

    def test_empty_headers_corrupt_csv_and_encoding_fail_before_writes(self) -> None:
        self.run_generator()
        original = self.snapshot()
        header = ",".join(generator.REQUIRED_COLUMNS)
        for contents in ("", header + "\n", "profession,request\nfarmer,coal\n", header + ",offer\n", header + '\nfarmer,1,"unterminated'):
            with self.subTest(contents=contents):
                self.source.write_text(contents, encoding="utf-8")
                result = self.invoke()
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(self.source), result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.snapshot(), original)
        self.source.write_bytes(b"\xff")
        self.assertIn("UTF-8", self.invoke().stderr)
        self.assertEqual(self.snapshot(), original)

    def test_unreadable_dependency_errors(self) -> None:
        with patch.object(Path, "read_text", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(generator.GenerationError, "--item-ids"):
                self.run_generator()
        with patch.object(generator, "load_item_ids", return_value=self.item_ids), patch.object(Path, "open", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(generator.GenerationError, "--csv"):
                self.run_generator()
        with self.assertRaisesRegex(generator.GenerationError, "directory"):
            generator.load_item_ids(self.root)
        self.assertFalse(self.output.exists())

    def test_regeneration_is_deterministic_and_removes_only_stale_owned_configs(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        self.run_generator()
        first = self.snapshot()
        self.run_generator()
        self.assertEqual(self.snapshot(), first)
        note = self.reports / "notes.txt"
        note.write_text("Keep me", encoding="utf-8")
        manual = self.output / "mason.json"
        manual.write_text('{"manual": true}', encoding="utf-8")
        self.write_rows([{}])
        self.run_generator()
        self.assertFalse((self.output / "cleric.json").exists())
        self.assertEqual(note.read_text(), "Keep me")
        self.assertEqual(manual.read_text(), '{"manual": true}')
        self.write_rows([{key: "" for key in generator.TRADE_COLUMNS}])
        self.run_generator()
        self.assertFalse((self.output / "farmer.json").exists())
        self.assertTrue(manual.exists())

    def test_unowned_outputs_and_invalid_manifests_are_preserved(self) -> None:
        conflict = self.output / "farmer.json"
        conflict.parent.mkdir(parents=True)
        conflict.write_text("Unrelated", encoding="utf-8")
        with self.assertRaisesRegex(generator.GenerationError, "not recorded as generator-owned"):
            self.run_generator()
        self.assertEqual(conflict.read_text(), "Unrelated")
        conflict.unlink()
        self.run_generator()
        summary_path = self.reports / generator.SUMMARY_FILENAME
        marker = "generator: generate_villager_trades\n"
        for content in (
            '{"unrelated": true}', "not a generator report", marker,
            marker + "generated files:\n  ../outside.json\n  summary.txt\n",
            marker + "generated files:\nsummary.txt\n",
            marker + "generated files:\n  skipped_rows.csv\n",
            marker + "generated files:\ngenerated files:\n  summary.txt\n",
        ):
            summary_path.write_text(content, encoding="utf-8")
            original = self.snapshot()
            with self.assertRaises(generator.GenerationError):
                self.run_generator()
            self.assertEqual(self.snapshot(), original)

    def test_legacy_json_migrates_to_text_and_stale_configs_are_removed(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        summary = self.run_generator()
        self.make_legacy_outputs(summary)
        note = self.reports / "notes.txt"
        note.write_text("Keep me", encoding="utf-8")
        self.write_rows([{}])
        summary = self.run_generator()
        self.assertTrue((self.reports / "summary.txt").exists())
        self.assertFalse((self.reports / "summary.json").exists())
        self.assertFalse((self.output / "cleric.json").exists())
        self.assertFalse(self.legacy.exists())
        self.assertEqual(note.read_text(), "Keep me")
        self.assertEqual(generator.previous_outputs(self.layout).files, self.owned_paths(summary))
        # Once a text summary is authoritative, unrelated JSON files remain unrelated.
        unrelated = self.reports / "summary.json"
        unrelated.write_text('{"manual": true}', encoding="utf-8")
        self.run_generator()
        self.assertEqual(unrelated.read_text(), '{"manual": true}')

    def test_legacy_generated_text_layout_migrates_and_preserves_unrelated_files(self) -> None:
        for preserve_unrelated in (False, True):
            with self.subTest(preserve_unrelated=preserve_unrelated):
                summary = self.run_generator()
                original_config = (self.output / "farmer.json").read_bytes()
                original_report = (self.reports / "skipped_rows.csv").read_bytes()
                self.make_legacy_outputs(summary, json_summary=False)
                note = self.legacy / "notes.txt"
                manual = self.legacy / generator.LEGACY_CONFIG_DIR / "mason.json"
                if preserve_unrelated:
                    note.write_text("Keep this note", encoding="utf-8")
                    manual.write_text('{"manual": true}', encoding="utf-8")
                self.run_generator()
                self.assertEqual((self.output / "farmer.json").read_bytes(), original_config)
                self.assertEqual((self.reports / "skipped_rows.csv").read_bytes(), original_report)
                self.assertFalse((self.legacy / "summary.txt").exists())
                self.assertFalse((self.legacy / "skipped_rows.csv").exists())
                self.assertFalse((self.legacy / generator.LEGACY_CONFIG_DIR / "farmer.json").exists())
                if preserve_unrelated:
                    self.assertEqual(note.read_text(), "Keep this note")
                    self.assertEqual(manual.read_text(), '{"manual": true}')
                else:
                    self.assertFalse(self.legacy.exists())

    def test_changed_config_directory_cannot_reuse_a_different_layouts_summary(self) -> None:
        self.run_generator()
        original = self.snapshot()
        other_output = self.root / "other_configs"
        with self.assertRaisesRegex(generator.GenerationError, "different output directories"):
            generator.generate(self.source, self.registry, other_output, report_dir=self.reports)
        self.assertEqual(self.snapshot(), original)
        self.assertFalse(other_output.exists())

    def test_invalid_legacy_json_cannot_claim_existing_outputs(self) -> None:
        summary = self.run_generator()
        self.make_legacy_outputs(summary)
        legacy_path = self.legacy / "summary.json"
        for contents in (
            "not json", '{"unrelated": true}',
            '{"generator":"generate_villager_trades","generated_files":["../outside.json","summary.json"]}',
            '{"generator":"generate_villager_trades","generated_files":["skipped_rows.csv"]}',
        ):
            legacy_path.write_text(contents, encoding="utf-8")
            original = self.snapshot()
            result = self.invoke()
            self.assertEqual(result.returncode, 1)
            self.assertIn("summary.json", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(self.snapshot(), original)

    def test_failed_text_summary_commit_restores_legacy_json_and_stale_files(self) -> None:
        self.write_rows([{}, {"profession": "cleric"}])
        summary = self.run_generator()
        self.make_legacy_outputs(summary)
        original = self.snapshot()
        self.write_rows([{"request": "2 coal"}])
        replace = os.replace

        def fail_summary_commit(source, destination):
            if Path(destination).name == generator.SUMMARY_FILENAME:
                raise PermissionError("summary is open")
            return replace(source, destination)

        with patch.object(generator.os, "replace", side_effect=fail_summary_commit):
            with self.assertRaisesRegex(generator.GenerationError, "were restored"):
                self.run_generator()
        self.assertEqual(self.snapshot(), original)
        self.assertFalse((self.reports / "summary.txt").exists())
        self.assertFalse(list(self.root.rglob(".cvt-stage-*")))

    def test_input_path_cannot_be_replaced_by_an_output(self) -> None:
        self.reports.mkdir(parents=True)
        self.source = self.reports / "skipped_rows.csv"
        self.write_rows([{}])
        original = self.source.read_bytes()
        with self.assertRaisesRegex(generator.GenerationError, "replace an input"):
            self.run_generator()
        self.assertEqual(self.source.read_bytes(), original)

    def test_output_failures_are_friendly_and_rollback_replaced_files(self) -> None:
        self.run_generator()
        original = self.snapshot()
        with patch.object(generator.tempfile, "mkdtemp", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(generator.GenerationError, "Check write permissions"):
                self.run_generator()
        self.assertEqual(self.snapshot(), original)
        self.write_rows([{"profession": "cleric"}, {"request": "2 coal"}])
        replace = os.replace
        replacements = 0

        def fail_second_replace(source, destination):
            nonlocal replacements
            replacements += 1
            if replacements == 2:
                raise PermissionError("file is open")
            return replace(source, destination)

        with patch.object(generator.os, "replace", side_effect=fail_second_replace):
            with self.assertRaisesRegex(generator.GenerationError, "were restored"):
                self.run_generator()
        self.assertEqual(self.snapshot(), original)
        self.assertFalse(list(self.root.rglob(".cvt-stage-*")))

    def test_report_staging_failure_preserves_both_destinations(self) -> None:
        self.run_generator()
        original = self.snapshot()
        self.write_rows([{"request": "2 coal"}])
        mkdtemp = generator.tempfile.mkdtemp

        def fail_report_staging(*args, **kwargs):
            if Path(kwargs["dir"]) == self.reports.resolve():
                raise PermissionError("report directory access denied")
            return mkdtemp(*args, **kwargs)

        with patch.object(generator.tempfile, "mkdtemp", side_effect=fail_report_staging):
            with self.assertRaisesRegex(generator.GenerationError, "--report-dir"):
                self.run_generator()
        self.assertEqual(self.snapshot(), original)
        self.assertFalse(list(self.root.rglob(".cvt-stage-*")))

    def test_cli_success_skip_status_and_max_trades_validation(self) -> None:
        self.write_rows([{}, {"offer": "?"}])
        result = self.invoke("--max-trades", "3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Generated 1 trades", result.stdout)
        self.assertIn("summary.txt", result.stdout)
        self.assertNotIn("summary.json", result.stdout)
        self.assertEqual(self.config()["maxTrades"], 3)
        original = self.snapshot()
        for value in ("0", "-1", "nope", "1.5", "2147483648"):
            result = self.invoke("--max-trades", value)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--max-trades", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(self.snapshot(), original)

    def test_original_csv_baseline_and_emitted_registry_membership(self) -> None:
        source = generator.PROJECT_ROOT / "docs/trade/Custom Villager Trades (1.21.1) - 3. Sorted Output.csv"
        if not source.exists() or not generator.DEFAULT_ITEM_IDS.exists():
            self.skipTest("Original workshop CSV and registry snapshot are external integration inputs.")
        original = source.read_bytes()
        summary = generator.generate(source, generator.DEFAULT_ITEM_IDS, self.output, report_dir=self.reports)
        self.assertEqual(summary["counts"], {
            "input_rows": 325, "generated_trades": 129, "skipped_rows": 96,
            "ignored_rows": 100, "professions": 13, "issues": 159,
        })
        registry = generator.load_item_ids(generator.DEFAULT_ITEM_IDS)
        for path in self.output.glob("*.json"):
            config = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(config["trades"])
            for trade in config["trades"]:
                for key in ("request", "additionalRequest", "offer"):
                    if key in trade:
                        self.assertIn(trade[key]["itemKey"], registry)
        self.assertEqual(source.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
