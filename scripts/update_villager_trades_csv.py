"""Download the published trade CSV; optionally run generation with --generate.

Python 3.10+, standard library only. See docs/trade/README.md.
"""

from __future__ import annotations

import argparse
import csv
import http.client
import io
import os
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import generate_villager_trades as generator
except ModuleNotFoundError:
    # Download-only use remains available without the sibling generator.
    generator = None


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEST = PROJECT_ROOT / "docs/trade/custom_trades.csv"
GENERATOR_SCRIPT = Path(__file__).resolve().with_name("generate_villager_trades.py")
# Published source used when --url is omitted; the CLI can override it.
DEFAULT_URL = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vQia7-u4C_ndmDlBPGnJtwQHKPnguriEG7othqUp6zV6MmXRjz7QxIRVh__ylkEny0G5PAGOOt3Z8E4/"
    "pub?gid=1491219249&single=true&output=csv"
)
REQUIRED_COLUMNS = (
    "profession", "trade_level", "buy", "reward", "type", "max_uses",
    "villager_experience", "price_multiplier", "reward components",
)
TIMEOUT = 30
TRADE_COLUMNS = ("buy", "reward", "max_uses", "villager_experience", "price_multiplier", "reward components")


class UpdateError(Exception):
    """An expected failure with an actionable CLI message."""


def validate_csv(data: bytes) -> int:
    try:
        text = data.decode("utf-8-sig")
        if text.lstrip().lower().startswith(("<!doctype html", "<html")):
            raise UpdateError("The download is an HTML page, not CSV. Check --url and publish the selected tab as CSV with public access.")
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        header = next(reader, None)
        if header is None:
            raise UpdateError("The downloaded CSV is empty. Check the published tab and --url.")
        header = [name.strip() for name in header]
        if len(set(header)) != len(header):
            raise UpdateError("The downloaded CSV has duplicate headers. Correct the sheet headers and republish.")
        missing = [name for name in REQUIRED_COLUMNS if name not in header]
        if missing:
            raise UpdateError(f"The downloaded CSV is missing headers: {', '.join(missing)}. Check the published tab and --url.")
        populated = 0
        for values in reader:
            row = dict(zip(header, values))
            if any(row.get(name, "").strip() for name in TRADE_COLUMNS):
                populated += 1
        if not populated:
            raise UpdateError("The downloaded CSV has no populated trade rows. Check the selected tab before updating the local snapshot.")
        return populated
    except UnicodeError as error:
        raise UpdateError("The downloaded CSV is not valid UTF-8. Check the CSV publishing format and --url.") from error
    except csv.Error as error:
        raise UpdateError(f"The downloaded CSV has broken quoting/formatting: {error}. Fix or republish the sheet; the local CSV was not changed.") from error


def download(url: str) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise UpdateError("--url must be an HTTPS published CSV URL. Use the Link/CSV publishing option in Google Sheets.")
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            if not 200 <= response.status < 300:
                raise UpdateError(f"The CSV server returned HTTP {response.status}. Check --url and public publishing access.")
            if response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() == "text/html":
                raise UpdateError("The server returned HTML instead of CSV. Check --url and public publishing access.")
            return response.read()
    except urllib.error.HTTPError as error:
        raise UpdateError(f"CSV download failed with HTTP {error.code}. Check --url and public publishing access; the local CSV was not changed.") from error
    except (OSError, urllib.error.URLError, http.client.HTTPException, ValueError) as error:
        raise UpdateError(f"CSV download failed ({error}). Check the network and --url, then retry; no older CSV will be used for generation.") from error


def check_destination(path: Path) -> None:
    for candidate in (*reversed(path.parents), path):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
            raise UpdateError(f"Destination or backup path '{candidate}' is a link/junction. Choose a regular file with --dest.")
        expected = stat.S_ISREG if candidate == path else stat.S_ISDIR
        if not expected(info.st_mode):
            raise UpdateError(f"Destination or backup path '{candidate}' has the wrong file/directory type. Choose another --dest.")


def replace_snapshot(dest: Path, data: bytes) -> bool:
    """Keep one byte-verified previous snapshot, promoting it before the new CSV."""
    backup = dest.with_name(dest.name + ".bak")
    temporary: list[Path] = []
    try:
        check_destination(dest)
        check_destination(backup)
        previous = dest.read_bytes() if dest.exists() else None
        if previous == data:
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)

        def stage(contents: bytes) -> Path:
            with tempfile.NamedTemporaryFile(prefix=".trade-csv-", suffix=".tmp", dir=dest.parent, delete=False) as handle:
                path = Path(handle.name)
                temporary.append(path)
                handle.write(contents)
            return path

        new_csv = stage(data)
        if previous is not None:
            old_csv = stage(previous)
            if old_csv.read_bytes() != previous:
                raise UpdateError(f"Backup verification failed for '{dest}'. The current CSV was not replaced; check the disk and retry.")
            os.replace(old_csv, backup)
            if backup.read_bytes() != previous:
                raise UpdateError(f"Backup verification failed for '{backup}'. The current CSV was not replaced; check the disk and retry.")
        os.replace(new_csv, dest)
        return True
    except (OSError, ValueError) as error:
        raise UpdateError(f"Could not update CSV '{dest}' or backup '{backup}' ({error}). Check permissions, free space and open files. The previous CSV was not replaced.") from error
    finally:
        for path in temporary:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL, help="Published HTTPS CSV URL (defaults to the configured Google Sheets tab).")
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST, help=f"Local CSV destination (default: {DEFAULT_DEST}).")
    parser.add_argument("--generate", action="store_true", help="Run generation after a successful download, including unchanged snapshots.")
    args = parser.parse_args(argv)
    try:
        dest = Path(os.path.abspath(args.dest))
        backup = dest.with_name(dest.name + ".bak")
        protected = {Path(__file__).resolve(), GENERATOR_SCRIPT.resolve()}
        if generator is not None:
            protected.add(generator.ITEM_IDS_PATH.resolve())
            protected.add(generator.ITEM_TAGS_PATH.resolve())
            protected.add(generator.SELL_MAP_CONFIG_PATH.resolve())
        check_destination(dest)
        check_destination(backup)
        if any(path.resolve() in protected for path in (dest, backup)):
            raise UpdateError(f"Destination '{dest}' or its backup would replace a script, registry or trade-config input. Choose another --dest.")
        if args.generate and (generator is None or not GENERATOR_SCRIPT.is_file()):
            raise UpdateError(f"Generator script '{GENERATOR_SCRIPT}' is missing. Restore it before using --generate.")
        data = download(args.url)
        populated = validate_csv(data)
        changed = replace_snapshot(dest, data)
        print(f"{'Updated' if changed else 'Unchanged'} CSV: {dest} ({populated} populated rows)", flush=True)
        if changed and backup.exists():
            print(f"Previous CSV backup: {backup}", flush=True)
        if not args.generate:
            return 0
        command = [sys.executable, str(GENERATOR_SCRIPT), "--csv", str(dest)]
        try:
            result = subprocess.run(command, check=False)
        except OSError as error:
            raise UpdateError(f"CSV download succeeded, but could not start generator '{GENERATOR_SCRIPT}' ({error}). The new CSV and any previous .bak were retained.") from error
        if result.returncode:
            print(f"Error: CSV download succeeded, but generation failed (exit {result.returncode}). The downloaded CSV and any previous .bak were retained.", file=sys.stderr)
        return result.returncode if result.returncode >= 0 else 1
    except (UpdateError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
