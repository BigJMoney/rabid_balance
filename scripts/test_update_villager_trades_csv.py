from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_villager_trades_csv as updater
import generate_villager_trades as generator

HEADER = b"profession,trade_level,buy,reward,type,max_uses,villager_experience,price_multiplier,reward components,Completed\r\n"
CSV = HEADER + b"farmer,1,8 coal,emerald,,10,2,0.2,,FALSE\r\n"


class UpdaterTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.dest = self.root / "trades.csv"
        self.backup = self.root / "trades.csv.bak"

    def run_update(self, *extra, data=CSV):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(updater, "download", return_value=data), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = updater.main(["--dest", str(self.dest), *extra])
        self.assertNotIn("Traceback", stderr.getvalue())
        return result, stdout.getvalue(), stderr.getvalue()

    def test_first_download_and_rolling_backup_preserve_exact_bytes(self):
        self.assertEqual(self.run_update()[0], 0)
        self.assertEqual(self.dest.read_bytes(), CSV)
        self.assertFalse(self.backup.exists())
        changed = b"\xef\xbb\xbf" + CSV.replace(b"8 coal", b"9 coal")
        self.assertEqual(self.run_update(data=changed)[0], 0)
        self.assertEqual(self.backup.read_bytes(), CSV)
        self.assertEqual(self.dest.read_bytes(), changed)
        self.run_update(data=CSV)
        self.assertEqual(self.backup.read_bytes(), changed)
        self.assertEqual(list(self.root.glob(".trade-csv-*")), [])

    def test_unchanged_download_does_not_rotate_backup(self):
        self.dest.write_bytes(CSV)
        self.backup.write_bytes(b"older")
        before = self.dest.stat().st_mtime_ns
        result, out, _ = self.run_update()
        self.assertEqual(result, 0)
        self.assertIn("Unchanged", out)
        self.assertEqual(self.backup.read_bytes(), b"older")
        self.assertEqual(self.dest.stat().st_mtime_ns, before)

    def test_url_uses_declared_default_and_accepts_override(self):
        for extra, expected in (([], updater.DEFAULT_URL), (["--url", "https://example.com/trades.csv"], "https://example.com/trades.csv")):
            with self.subTest(extra=extra), patch.object(updater, "download", return_value=CSV) as fetch, \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(updater.main(["--dest", str(self.dest), *extra]), 0)
                fetch.assert_called_once_with(expected)

    def test_structural_validation_leaves_trade_issues_to_generator(self):
        self.assertEqual(set(updater.REQUIRED_COLUMNS), set(generator.REQUIRED_COLUMNS))
        self.assertEqual(updater.TRADE_COLUMNS, generator.TRADE_COLUMNS)
        self.assertEqual(updater.validate_csv(CSV), 1)
        self.assertEqual(updater.validate_csv(b"\xef\xbb\xbf" + CSV), 1)
        self.assertEqual(updater.validate_csv(HEADER + b"farmer,1,?\n"), 1)
        self.assertEqual(updater.validate_csv(CSV.replace(b"8 coal", b"? example:bad")), 1)
        reordered = b"reward components,price_multiplier,villager_experience,max_uses,reward,buy,type,trade_level, profession \n,0.2,2,10,emerald,coal,,1,farmer\n"
        self.assertEqual(updater.validate_csv(reordered), 1)

    def test_enchanted_rows_and_type_only_scaffolds(self):
        scaffold = b"farmer,1,,,sell_enchanted_tool,,,,,FALSE\r\n"
        with self.assertRaisesRegex(updater.UpdateError, "no populated trade rows"):
            updater.validate_csv(HEADER + scaffold)
        book = b"librarian,2,emerald,,sell_enchanted_book,1,10,0.2,,FALSE\r\n"
        self.assertEqual(updater.validate_csv(HEADER + scaffold + book), 1)
        # Download validation remains structural; the generator reports the bad currency.
        self.assertEqual(updater.validate_csv(HEADER + book.replace(b"emerald", b"5-64 emerald + book")), 1)

    def test_tagged_and_dyed_downloads_stay_structural(self):
        tagged = CSV.replace(b"emerald,,", b"9 #minecraft:wool,,")
        dyed = CSV.replace(b"emerald,,", b"leather_leggings,sell_dyed_armor,")
        with patch.object(generator, "ITEM_TAGS_PATH", self.root / "missing.json"):
            for data in (tagged, dyed):
                self.assertEqual(self.run_update(data=data)[0], 0)

    def test_component_header_scaffolds_and_syntax_remain_structural(self):
        only_components = HEADER + b"farmer,1,,,,,,,x=[,FALSE\r\n"
        self.assertEqual(updater.validate_csv(only_components), 1)
        self.assertEqual(updater.validate_csv(CSV.replace(b",,FALSE", b",x=[,FALSE")), 1)
        self.assertEqual(updater.validate_csv(CSV.replace(b"8 coal,emerald,,", b"emerald + arrow,tipped_arrow,sell_potion,")), 1)
        self.dest.write_bytes(CSV)
        self.backup.write_bytes(b"previous")
        old_header = CSV.replace(b",reward components", b"")
        with patch.object(updater.subprocess, "run") as run:
            code, _, error = self.run_update("--generate", data=old_header)
        self.assertEqual(code, 1)
        self.assertIn("missing headers: reward components", error)
        run.assert_not_called()
        self.assertEqual(self.dest.read_bytes(), CSV)
        self.assertEqual(self.backup.read_bytes(), b"previous")

    def test_component_and_potion_download_generates_with_isolated_destinations(self):
        self.dest.write_bytes(CSV)
        registry = self.root / "registry.json"
        registry.write_text(json.dumps(["minecraft:emerald", "minecraft:arrow", "minecraft:tipped_arrow", "minecraft:suspicious_stew"]), encoding="utf-8")
        data = HEADER + (b'farmer,4,emerald,3 suspicious_stew,,3,8,0.5,"suspicious_stew_effects=[{id=night_vision, duration=100}]",TRUE\r\n'
                         b'fletcher,5,2 emerald + 4 arrow,4 tipped_arrow,sell_potion,3,25,0.2,,TRUE\r\n')
        output, reports = self.root / "output", self.root / "reports"

        def run_generator(command, **kwargs):
            with patch.object(generator, "ITEM_IDS_PATH", registry), patch.object(generator, "OUTPUT_DIR", output), patch.object(generator, "REPORT_DIR", reports):
                return subprocess.CompletedProcess(command, generator.main(command[2:]))

        with patch.object(updater.subprocess, "run", side_effect=run_generator):
            code, _, error = self.run_update("--generate", data=data)
        self.assertEqual(code, 0, error)
        farmer = json.loads((output / "farmer.json").read_text(encoding="utf-8"))
        self.assertEqual(farmer["trades"]["expert"][0]["reward"]["components"], {"suspicious_stew_effects": [{"id": "night_vision", "duration": 100}]})
        fletcher = json.loads((output / "fletcher.json").read_text(encoding="utf-8"))
        self.assertEqual(fletcher["trades"]["master"][0]["type"], "villagertradingplus:sell_potion")
        self.assertEqual(self.dest.read_bytes(), data)
        self.assertEqual(self.backup.read_bytes(), CSV)

    def test_bad_downloads_preserve_csv_backup_and_do_not_generate(self):
        self.dest.write_bytes(CSV)
        self.backup.write_bytes(b"older")
        cases = [b"", b"\xff", b"<html>login</html>", b"<!DOCTYPE html>oops", b"wrong,headers\na,b\n",
                 HEADER + b'"unfinished', HEADER, HEADER + b"farmer,1,,,,,,,,FALSE\n", HEADER.replace(b",Completed", b",buy") + b"data\n",
                 CSV.replace(b",type", b"").replace(b"emerald,,", b"emerald,")]
        for data in cases:
            with self.subTest(data=data), patch.object(updater.subprocess, "run") as run:
                result, _, error = self.run_update("--generate", data=data)
                self.assertEqual(result, 1)
                self.assertIn("Error:", error)
                run.assert_not_called()
                self.assertEqual(self.dest.read_bytes(), CSV)
                self.assertEqual(self.backup.read_bytes(), b"older")

    def test_download_timeout_http_error_and_html_response(self):
        for failure in (TimeoutError("timed out"), urllib.error.URLError("offline"), urllib.error.HTTPError("https://example.com", 403, "denied", {}, None)):
            with self.subTest(failure=failure), patch.object(updater.urllib.request, "urlopen", side_effect=failure):
                with self.assertRaises(updater.UpdateError):
                    updater.download("https://example.com/trades.csv")
        response = SimpleNamespace(status=200, headers={"Content-Type": "text/html"})
        with patch.object(updater.urllib.request, "urlopen") as request:
            request.return_value.__enter__.return_value = response
            with self.assertRaisesRegex(updater.UpdateError, "HTML"):
                updater.download(updater.DEFAULT_URL)

    def test_redirected_csv_response_and_timeout_argument(self):
        # urllib follows redirects; a final successful response is consumed without authentication.
        response = SimpleNamespace(status=200, headers={"Content-Type": "text/csv; charset=utf-8"}, read=lambda: CSV)
        with patch.object(updater.urllib.request, "urlopen") as request:
            request.return_value.__enter__.return_value = response
            self.assertEqual(updater.download(updater.DEFAULT_URL), CSV)
            request.assert_called_once_with(updater.DEFAULT_URL, timeout=30)
        with self.assertRaises(updater.UpdateError):
            updater.download("file:///local.csv")

    def test_network_failure_never_uses_existing_snapshot(self):
        self.dest.write_bytes(CSV)
        with patch.object(updater, "download", side_effect=updater.UpdateError("offline")), patch.object(updater.subprocess, "run") as run, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(updater.main(["--dest", str(self.dest), "--generate"]), 1)
        run.assert_not_called()
        self.assertEqual(self.dest.read_bytes(), CSV)

    def test_failed_backup_and_failed_csv_replacement(self):
        old = CSV.replace(b"8 coal", b"7 coal")
        self.dest.write_bytes(old)
        self.backup.write_bytes(b"older")
        replace = os.replace
        for fail_path in (self.backup, self.dest):
            with self.subTest(fail_path=fail_path):
                def fail(source, destination):
                    if Path(destination) == fail_path:
                        raise PermissionError("locked")
                    return replace(source, destination)
                with patch.object(updater.os, "replace", side_effect=fail), patch.object(updater.subprocess, "run") as run:
                    result, _, error = self.run_update("--generate")
                self.assertEqual(result, 1)
                self.assertIn(str(fail_path), error)
                self.assertEqual(self.dest.read_bytes(), old)
                self.assertEqual(self.backup.read_bytes(), b"older" if fail_path == self.backup else old)
                run.assert_not_called()
                self.assertEqual(list(self.root.glob(".trade-csv-*")), [])

    def test_generation_failure_and_unchanged_case(self):
        self.dest.write_bytes(CSV.replace(b"8 coal", b"7 coal"))
        with patch.object(updater.subprocess, "run", return_value=SimpleNamespace(returncode=1)) as run:
            result, _, error = self.run_update("--generate")
            self.assertEqual(result, 1)
            self.assertIn("download succeeded", error)
            command = run.call_args.args[0]
            self.assertEqual(command, [sys.executable, str(updater.GENERATOR_SCRIPT), "--csv", str(self.dest)])
        self.assertEqual(self.dest.read_bytes(), CSV)
        self.assertIn(b"7 coal", self.backup.read_bytes())
        with patch.object(updater.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            self.assertEqual(self.run_update("--generate")[0], 0)
            run.assert_called_once()

    def test_download_only_and_generator_start_failure(self):
        with patch.object(updater.subprocess, "run") as run:
            self.assertEqual(self.run_update()[0], 0)
            run.assert_not_called()
        with patch.object(updater.subprocess, "run", side_effect=OSError("cannot start")):
            result, _, error = self.run_update("--generate")
            self.assertEqual(result, 1)
            self.assertIn("could not start generator", error)
            self.assertEqual(self.dest.read_bytes(), CSV)

    def test_optional_generation_with_configured_paths(self):
        if not updater.DEFAULT_DEST.is_file() or not generator.ITEM_IDS_PATH.is_file():
            self.skipTest("The configured CSV and registry are external integration inputs.")
        data = updater.DEFAULT_DEST.read_bytes()
        try:
            updater.validate_csv(data)
        except updater.UpdateError as error:
            self.assertIn("missing headers: reward components", str(error))
            owned = generator.read_ownership(generator.OutputLayout(generator.OUTPUT_DIR, generator.REPORT_DIR))
            before = {path: path.read_bytes() for path in owned}
            backup = Path(str(updater.DEFAULT_DEST) + ".bak")
            before_backup = backup.read_bytes() if backup.exists() else None
            with patch.object(updater, "download", return_value=data), patch.object(updater.subprocess, "run") as run, \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(updater.main(["--generate"]), 1)
                run.assert_not_called()
            self.assertEqual(updater.DEFAULT_DEST.read_bytes(), data)
            self.assertEqual(backup.read_bytes() if backup.exists() else None, before_backup)
            self.assertEqual({path: path.read_bytes() for path in owned}, before)
            return
        stderr = io.StringIO()
        with patch.object(updater, "download", return_value=data), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(stderr):
            result = updater.main(["--generate"])
        self.assertEqual(result, 0, stderr.getvalue())
        owned_files = generator.read_ownership(generator.OutputLayout(generator.OUTPUT_DIR, generator.REPORT_DIR))
        for path in owned_files:
            if path.suffix == ".json":
                document = json.loads(path.read_text(encoding="utf-8"))
                self.assertIn("trades", document)
        self.assertEqual(updater.DEFAULT_DEST.read_bytes(), data)

    def test_missing_generator_and_protected_paths_fail_before_downloading(self):
        with patch.object(updater, "GENERATOR_SCRIPT", self.root / "missing.py"), patch.object(updater, "download") as fetch, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(updater.main(["--dest", str(self.dest), "--generate"]), 1)
            fetch.assert_not_called()
        for setting in ("ITEM_IDS_PATH", "ITEM_TAGS_PATH", "SELL_MAP_CONFIG_PATH"):
            for backup_collision in (False, True):
                dependency = self.root / ("registry.json.bak" if backup_collision else "registry.json")
                dest = dependency.with_name("registry.json")
                with self.subTest(setting=setting, backup_collision=backup_collision), \
                        patch.object(generator, setting, dependency), patch.object(updater, "download") as fetch, \
                        contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(updater.main(["--dest", str(dest)]), 1)
                    fetch.assert_not_called()

    def test_map_download_only_does_not_require_or_validate_lookup(self):
        data = CSV.replace(b"8 coal,emerald,,", b"10 emerald + map,woodland_explorer_map,sell_map,")
        with patch.object(generator, "SELL_MAP_CONFIG_PATH", self.root / "missing.json"):
            self.assertEqual(self.run_update(data=data)[0], 0)
        self.assertEqual(self.dest.read_bytes(), data)

    def test_map_download_and_generation_with_missing_or_valid_config(self):
        self.dest.write_bytes(CSV)
        registry = self.root / "registry.json"
        registry.write_text(json.dumps(["minecraft:emerald", "minecraft:map", "minecraft:filled_map"]), encoding="utf-8")
        maps, output, reports = self.root / "maps.json", self.root / "output", self.root / "reports"
        data = CSV.replace(b"8 coal,emerald,,", b"10 emerald + map,woodland_explorer_map,sell_map,")
        config = [{"item": "minecraft:woodland_explorer_map", "structure_id": "minecraft:on_woodland_explorer_maps",
                   "name": "filled_map.mansion", "decoration": "mansion"}]

        def run_generator(command, **kwargs):
            with patch.object(generator, "ITEM_IDS_PATH", registry), patch.object(generator, "OUTPUT_DIR", output), \
                    patch.object(generator, "REPORT_DIR", reports), patch.object(generator, "SELL_MAP_CONFIG_PATH", maps):
                return subprocess.CompletedProcess(command, generator.main(command[2:]))

        with patch.object(updater.subprocess, "run", side_effect=run_generator):
            code, _, error = self.run_update("--generate", data=data)
        self.assertEqual(code, 1)
        self.assertIn("SELL_MAP_CONFIG_PATH", error)
        self.assertIn("CSV download succeeded", error)
        self.assertEqual(self.dest.read_bytes(), data)
        self.assertEqual(self.backup.read_bytes(), CSV)
        self.assertFalse(output.exists())
        self.assertFalse(reports.exists())
        maps.write_text(json.dumps(config), encoding="utf-8-sig")
        with patch.object(updater.subprocess, "run", side_effect=run_generator):
            code, _, error = self.run_update("--generate", data=data)
        self.assertEqual(code, 0, error)
        document = json.loads((output / "farmer.json").read_text(encoding="utf-8"))
        self.assertEqual(document["trades"]["novice"][0]["decoration"], "minecraft:mansion")
        self.assertEqual(self.dest.read_bytes(), data)
        self.assertEqual(self.backup.read_bytes(), CSV)

    def test_destination_types_and_reparse_points(self):
        self.dest.mkdir()
        self.assertEqual(self.run_update()[0], 1)
        self.dest.rmdir()
        self.backup.mkdir()
        self.assertEqual(self.run_update()[0], 1)
        self.backup.rmdir()
        self.dest.write_bytes(CSV)
        original_lstat = Path.lstat
        def fake_lstat(path):
            info = original_lstat(path)
            if path == self.dest:
                return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
            return info
        with patch.object(Path, "lstat", fake_lstat), patch.object(updater.stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400, create=True):
            self.assertEqual(self.run_update()[0], 1)

    def test_argument_errors(self):
        cases = [[option, "unused", *switch] for option in ("--item-ids", "--item-tags", "--output-dir", "--report-dir", "--csv")
                 for switch in ([], ["--generate"])]
        for arguments in cases:
            with self.subTest(arguments=arguments), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as failure:
                    updater.main(arguments)
                self.assertEqual(failure.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
