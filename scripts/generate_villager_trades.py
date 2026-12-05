"""Generate ordinary Custom Villager Trades configs from a workshop CSV.

See docs/trade/README.md for dependencies and docs/trade/PLAN.md for the roadmap.
Python 3.10+; no third-party packages or network access required.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import re
import shutil
import stat
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ITEM_IDS = PROJECT_ROOT / "docs" / "loot_docs" / "minecraft_item_ids.json"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "config" / "custom_trades"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "docs" / "trade"
GENERATOR_NAME = "generate_villager_trades"
VERSION = "1.0"
CVT_SOURCE_COMMIT = "5e4668190fef4477332045607cc675404157d083"
LEGACY_CONFIG_DIR = "custom villager trades"
SUMMARY_FILENAME = "summary.txt"
LEGACY_SUMMARY_FILENAME = "summary.json"
GENERATED_FILES_SECTION = "generated files:"
REQUIRED_COLUMNS = (
    "profession", "tradeLevel", "request", "offer", "maxUses", "tradeExp", "priceMultiplier"
)
TRADE_COLUMNS = ("request", "offer", "maxUses", "tradeExp", "priceMultiplier")
PROFESSIONS = frozenset(
    "armorer butcher cartographer cleric farmer fisherman fletcher leatherworker "
    "librarian mason shepherd toolsmith weaponsmith".split()
)
RESOURCE_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")
ITEM_TOKEN = re.compile(r"(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+\Z")
ITEM_EXPRESSION = re.compile(
    r"(?:(?P<minimum>[0-9]+)(?:\s*[-\u2013]\s*(?P<maximum>[0-9]+))?\s+)?"
    r"(?P<item>(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+)\Z"
)
DECIMAL_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
INTEGER_MAX = 2_147_483_647
FLOAT_MAX = 3.4028234663852886e38
METADATA_ITEMS = {
    "minecraft:enchanted_book": "enchantments",
    "minecraft:suspicious_stew": "stew effects",
    "minecraft:potion": "potion effects",
    "minecraft:splash_potion": "potion effects",
    "minecraft:lingering_potion": "potion effects",
    "minecraft:tipped_arrow": "arrow effects",
    "minecraft:filled_map": "explorer map data",
}
CONFIG_FILENAMES = frozenset(f"{profession}.json" for profession in PROFESSIONS)
REPORT_FILENAMES = frozenset({"skipped_rows.csv", SUMMARY_FILENAME, LEGACY_SUMMARY_FILENAME})
LEGACY_OUTPUTS = frozenset({f"{LEGACY_CONFIG_DIR}/{name}" for name in CONFIG_FILENAMES} | REPORT_FILENAMES)
ALLOWED_OUTPUTS = CONFIG_FILENAMES | REPORT_FILENAMES | LEGACY_OUTPUTS


class GenerationError(Exception):
    """An actionable user-facing failure, without a Python traceback."""


@dataclass(frozen=True)
class OutputLayout:
    config_dir: Path
    report_dir: Path

    def destination(self, filename: str) -> Path:
        if filename in CONFIG_FILENAMES:
            return checked_destination(self.config_dir, filename)
        if filename in REPORT_FILENAMES:
            return checked_destination(self.report_dir, filename)
        raise GenerationError(f"Unknown output filename {filename!r}. Restore the summary or choose a fresh --report-dir.")


@dataclass
class OutputOwnership:
    files: set[Path]
    legacy_root: Path | None = None


@dataclass(frozen=True)
class Issue:
    csv_row: int
    profession: str
    trade_level: str
    field: str
    original_value: str
    reason_code: str
    explanation: str


ISSUE_COLUMNS = tuple(Issue.__dataclass_fields__)
AddIssue = Callable[[str, str, str], None]


def namespaced(value: str) -> str:
    return value if ":" in value else f"minecraft:{value}"


def input_error(kind: str, path: Path, error: Exception, option: str) -> GenerationError:
    if isinstance(error, FileNotFoundError):
        problem = "is missing"
    elif isinstance(error, IsADirectoryError) or path.is_dir():
        problem = "is a directory, but a file is required"
    elif isinstance(error, UnicodeError):
        problem = "is not valid UTF-8 text"
    else:
        problem = f"cannot be read ({error})"
    action = "Supply an item ID JSON export" if option == "--item-ids" else "Supply a CSV export"
    return GenerationError(
        f"The {kind} file '{path}' {problem}. {action} with {option} PATH; "
        "check the path, file encoding, and read permissions. See docs/trade/README.md."
    )


def load_item_ids(path: Path) -> set[str]:
    try:
        contents = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise input_error("item registry", path, error, "--item-ids") from error
    try:
        data = json.loads(contents)
    except (ValueError, RecursionError) as error:
        raise GenerationError(
            f"The item registry '{path}' is empty or contains invalid JSON ({error}). "
            "Supply a nonempty JSON list of namespaced item IDs with --item-ids PATH."
        ) from error
    if not isinstance(data, list) or not data:
        raise GenerationError(
            f"The item registry '{path}' must be a nonempty JSON list of item ID strings, "
            'for example ["minecraft:emerald", "minecraft:coal"]. Use --item-ids PATH.'
        )
    for index, item in enumerate(data, 1):
        if not isinstance(item, str) or not RESOURCE_ID.fullmatch(item):
            raise GenerationError(
                f"The item registry '{path}' has an invalid item ID at entry {index}: {item!r}. "
                "Every entry must be a lowercase namespaced ID such as 'minecraft:coal'. "
                "Fix the export or supply another file with --item-ids PATH."
            )
    return set(data)


def read_integer(value: str, field: str, minimum: int, maximum: int, add: AddIssue) -> int | None:
    if not re.fullmatch(r"[0-9]+", value.strip()):
        add(field, "invalid_integer", f"Expected a whole number from {minimum} to {maximum}.")
        return None
    try:
        number = int(value)
    except ValueError:
        number = maximum + 1
    if not minimum <= number <= maximum:
        add(field, "invalid_integer", f"Expected a whole number from {minimum} to {maximum}.")
        return None
    return number


def parse_item(value: str, field: str, registry: set[str], add: AddIssue) -> dict | None:
    value = value.strip()
    if not value:
        add(field, "missing_item", "An item is required; use '[quantity or range] item_id'.")
        return None

    # Inspect an annotated item's base too, so reports include independently fixable IDs.
    head, annotation, _ = value.partition("(")
    if annotation:
        add(field, "unsupported_annotation", "Item annotations and variant selection are deferred beyond v1.")
    match = ITEM_EXPRESSION.fullmatch(head.strip())
    if match is None:
        add(field, "malformed_item", f"Cannot parse {value!r}; use an item ID with an optional positive quantity or range.")
        candidate = head.strip().split()[-1] if head.strip() else ""
        item_id = namespaced(candidate) if ITEM_TOKEN.fullmatch(candidate) else None
    else:
        item_id = namespaced(match["item"])

    if item_id is not None:
        if item_id not in registry:
            add(field, "unknown_item", f"Item '{item_id}' is absent from the supplied registry; correct the CSV or refresh the registry.")
        if item_id == "minecraft:air":
            add(field, "empty_item", "Air cannot be used as a trade item.")
        feature = METADATA_ITEMS.get(item_id)
        if item_id.startswith("minecraft:") and item_id not in registry:
            name = item_id.split(":", 1)[1]
            if name.startswith("enchanted_"):
                feature = "enchantments"
            elif name.startswith("dyed_"):
                feature = "dyed equipment"
            elif name.endswith("_explorer_map"):
                feature = "explorer maps"
        if feature:
            add(field, "unsupported_feature", f"'{item_id}' requires {feature}, which v1 does not generate.")

    if match is None:
        return None
    minimum = read_integer(match["minimum"] or "1", field, 1, INTEGER_MAX, add)
    maximum = read_integer(match["maximum"], field, 1, INTEGER_MAX, add) if match["maximum"] else minimum
    if minimum is None or maximum is None:
        return None
    if maximum < minimum:
        add(field, "reversed_range", "The range maximum must be greater than or equal to its minimum.")
        return None
    item = {"itemKey": item_id, "amount": minimum}
    if maximum != minimum:
        # TradeItem.getAmount(): amount + RANDOM.nextInt(amountRange + 1).
        item["amountRange"] = maximum - minimum
    return item


def parse_trade(row: dict[str, str], csv_row: int, registry: set[str]) -> tuple[str, dict, list[Issue]]:
    issues: list[Issue] = []

    def add(field: str, code: str, explanation: str) -> None:
        issues.append(Issue(csv_row, row["profession"], row["tradeLevel"], field, row[field], code, explanation))

    profession = namespaced(row["profession"].strip())
    if profession not in {f"minecraft:{name}" for name in PROFESSIONS}:
        add("profession", "invalid_profession", "Use one of the 13 vanilla trading professions; modded professions are not supported in v1.")

    trade_level = read_integer(row["tradeLevel"], "tradeLevel", 1, 5, add)
    max_uses = read_integer(row["maxUses"], "maxUses", 1, INTEGER_MAX, add)
    trade_exp = read_integer(row["tradeExp"], "tradeExp", 0, INTEGER_MAX, add)
    multiplier_text = row["priceMultiplier"].strip()
    multiplier = float(multiplier_text) if DECIMAL_NUMBER.fullmatch(multiplier_text) else math.nan
    if not math.isfinite(multiplier) or not 0 <= multiplier <= FLOAT_MAX:
        add("priceMultiplier", "invalid_multiplier", "Expected a finite nonnegative number representable by CVT's Java float.")

    requests = row["request"].split("+")
    offers = row["offer"].split("+")
    if len(requests) > 2:
        add("request", "too_many_inputs", "CVT trades support at most two input items.")
    if len(offers) > 1:
        add("offer", "multiple_outputs", "A trade can give only one output stack; '+' cannot combine outputs.")
    parsed_requests = [parse_item(part, "request", registry, add) for part in requests]
    parsed_offers = [parse_item(part, "offer", registry, add) for part in offers]
    trade = {
        "request": parsed_requests[0],
        "offer": parsed_offers[0],
        "tradeLevel": trade_level,
        "maxUses": max_uses,
        "tradeExp": trade_exp,
        "priceMultiplier": multiplier,
    }
    if len(parsed_requests) == 2:
        trade["additionalRequest"] = parsed_requests[1]
    return profession, trade, issues


def convert_csv(path: Path, registry: set[str], max_trades: int) -> tuple[dict, list[Issue], dict]:
    configs: dict[str, dict] = {}
    issues: list[Issue] = []
    counts = {"input_rows": 0, "generated_trades": 0, "skipped_rows": 0, "ignored_rows": 0}
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            header = next(reader, None)
            if header is None:
                raise GenerationError(f"The CSV '{path}' is empty. Supply an export with a header and data rows using --csv PATH.")
            header = [column.strip() for column in header]
            missing = [column for column in REQUIRED_COLUMNS if column not in header]
            if missing:
                raise GenerationError(f"The CSV '{path}' is missing required headers: {', '.join(missing)}. Fix the export or use --csv PATH.")
            if len(header) != len(set(header)):
                raise GenerationError(f"The CSV '{path}' contains duplicate headers. Give each column a unique name and rerun with --csv PATH.")
            for csv_row, values in enumerate(reader, 2):
                counts["input_rows"] += 1
                row = dict(zip(header, values))
                row = {key: row.get(key, "") for key in header}
                if not values or (len(values) == len(header) and all(not row[key].strip() for key in TRADE_COLUMNS)):
                    counts["ignored_rows"] += 1
                    continue
                profession, trade, row_issues = parse_trade(row, csv_row, registry)
                if len(values) != len(header):
                    row_issues.insert(0, Issue(
                        csv_row, row["profession"], row["tradeLevel"], "row",
                        json.dumps(values, ensure_ascii=False), "column_count",
                        f"Expected {len(header)} CSV cells, found {len(values)}; check quoting and missing or extra commas.",
                    ))
                if row_issues:
                    counts["skipped_rows"] += 1
                    issues.extend(row_issues)
                    continue
                collection = configs.setdefault(profession, {
                    "profession": profession,
                    "removeOtherTrades": True,
                    "maxTrades": max_trades,
                    "trades": [],
                })
                collection["trades"].append(trade)
                counts["generated_trades"] += 1
    except (OSError, UnicodeError) as error:
        raise input_error("CSV", path, error, "--csv") from error
    except csv.Error as error:
        raise GenerationError(
            f"The CSV '{path}' has unrecoverable CSV formatting near physical line {reader.line_num}: {error}. "
            "Fix the quoting or re-export the CSV; existing outputs were not changed."
        ) from error
    if not counts["input_rows"]:
        raise GenerationError(f"The CSV '{path}' has a header but no data rows. Supply a populated export with --csv PATH.")
    return configs, issues, counts


def checked_destination(root: Path, relative: str) -> Path:
    if relative not in ALLOWED_OUTPUTS:
        raise GenerationError(f"The output summary lists an unsafe or unknown filename {relative!r}. Restore the summary or choose a fresh --report-dir.")
    destination = root / relative
    for part in (root, *destination.relative_to(root).parents, destination):
        # relative parents above are checked as absolute paths below.
        candidate = part if part.is_absolute() else root / part
        if candidate.exists() or candidate.is_symlink():
            attributes = candidate.lstat()
            if candidate.is_symlink() or getattr(attributes, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise GenerationError(f"Output path '{candidate}' is a link or junction. Choose regular directories with --output-dir and --report-dir.")
    if destination.exists() and not destination.is_file():
        raise GenerationError(f"Output path '{destination}' is not a regular file. Move it or choose another output/report directory.")
    return destination.resolve()


def previous_outputs(layout: OutputLayout) -> OutputOwnership:
    # Prefer the current reports, then recognize the former generated/ layout.
    summary_path = None
    root = layout.report_dir
    for candidate_root in (layout.report_dir, layout.report_dir / "generated"):
        for filename in (SUMMARY_FILENAME, LEGACY_SUMMARY_FILENAME):
            candidate = checked_destination(candidate_root, filename)
            if candidate.exists():
                summary_path, root = candidate, candidate_root
                break
        if summary_path is not None:
            break
    if summary_path is None:
        return OutputOwnership(set())
    legacy_json = summary_path.name == LEGACY_SUMMARY_FILENAME
    split_layout = False
    try:
        contents = summary_path.read_text(encoding="utf-8-sig")
        if legacy_json:
            summary = json.loads(contents)
            belongs_to_generator = isinstance(summary, dict) and summary.get("generator") == GENERATOR_NAME
            filenames = summary.get("generated_files") if belongs_to_generator else None
        else:
            lines = contents.splitlines()
            belongs_to_generator = bool(lines) and lines[0] == f"generator: {GENERATOR_NAME}"
            filenames = None
            if belongs_to_generator and lines.count(GENERATED_FILES_SECTION) == 1:
                entries = [line for line in lines[lines.index(GENERATED_FILES_SECTION) + 1:] if line]
                if all(line.startswith("  ") for line in entries):
                    filenames = [line[2:] for line in entries]
            split_layout = any(line.startswith(("trade config directory:", "reports directory:")) for line in lines)
            if split_layout:
                for label, directory in (("trade config directory:", layout.config_dir), ("reports directory:", layout.report_dir)):
                    declarations = [line for line in lines if line.startswith(label)]
                    expected = f"{label} {single_line(directory.resolve())}"
                    if declarations != [expected] or root.resolve() != layout.report_dir.resolve():
                        raise GenerationError(
                            f"Output summary '{summary_path}' describes different output directories. "
                            "Use its matching --output-dir and --report-dir, or choose a fresh report directory."
                        )
    except (OSError, ValueError, UnicodeError, RecursionError) as error:
        raise GenerationError(f"Cannot read output ownership from '{summary_path}': {error}. Restore it or choose a fresh --report-dir.") from error
    if not belongs_to_generator:
        raise GenerationError(f"Existing '{summary_path}' does not belong to this generator. Choose a fresh --report-dir to preserve unrelated files.")
    if (
        not isinstance(filenames, list)
        or not all(isinstance(name, str) for name in filenames)
        or summary_path.name not in filenames
    ):
        raise GenerationError(f"The ownership list in '{summary_path}' is invalid. Restore it or choose a fresh --report-dir.")
    try:
        if split_layout:
            owned = {layout.destination(filename) for filename in filenames}
        else:
            owned = set()
            for filename in filenames:
                if filename not in LEGACY_OUTPUTS:
                    raise GenerationError(f"Unknown legacy output filename {filename!r}.")
                owned.add(checked_destination(root, filename))
    except GenerationError as error:
        raise GenerationError(f"Cannot use output ownership from '{summary_path}': {error}") from error
    return OutputOwnership(owned, None if split_layout else root.resolve())


def write_outputs(layout: OutputLayout, payloads: dict[str, bytes], protected: set[Path]) -> None:
    """Stage and back up all owned files before replacement; roll back ordinary I/O failures."""
    stages: dict[Path, Path] = {}
    keep_backups = False
    try:
        ownership = previous_outputs(layout)
        owned = ownership.files
        destinations = {layout.destination(name): payload for name, payload in payloads.items()}
        summary_path = layout.destination(SUMMARY_FILENAME)
        for path in owned | destinations.keys():
            if path.resolve() in protected:
                raise GenerationError(f"Output '{path}' would replace an input file. Choose another output/report directory.")
            if path in destinations and path.exists() and path not in owned:
                raise GenerationError(f"Output '{path}' already exists and is not recorded as generator-owned. Choose another output/report directory or move the file.")
        # Stage beside each destination, so atomic replacement also works across drives.
        for parent in sorted({path.parent for path in destinations} | {path.parent for path in owned if path.exists()}):
            parent.mkdir(parents=True, exist_ok=True)
            stages[parent] = Path(tempfile.mkdtemp(prefix=".cvt-stage-", dir=parent)).resolve()
        staged_files = {}
        for path, payload in destinations.items():
            staged = stages[path.parent] / "new" / path.name
            staged.parent.mkdir(exist_ok=True)
            staged.write_bytes(payload)
            staged_files[path] = staged
        backups: dict[Path, Path] = {}
        for path in sorted(owned | destinations.keys()):
            if path.exists():
                backup = stages[path.parent] / "old" / path.name
                backup.parent.mkdir(exist_ok=True)
                shutil.copy2(path, backup)
                backups[path] = backup
        changed: list[Path] = []
        try:
            # The ownership summary is the final commit, after all other writes/removals.
            for path in sorted(destinations.keys() - {summary_path}):
                os.replace(staged_files[path], path)
                changed.append(path)
            for path in sorted(owned - destinations.keys()):
                if path.exists():
                    path.unlink()
                    changed.append(path)
            os.replace(staged_files[summary_path], summary_path)
            changed.append(summary_path)
        except OSError as error:
            restoration_errors = []
            for path in reversed(changed):
                try:
                    if path in backups:
                        os.replace(backups[path], path)
                    else:
                        path.unlink(missing_ok=True)
                except OSError as restoration_error:
                    restoration_errors.append(str(restoration_error))
            if restoration_errors:
                keep_backups = True
                raise GenerationError(
                    f"Could not finish writing outputs ({error}), and some files could not be restored. "
                    f"Original backups remain in: {', '.join(str(stage / 'old') for stage in stages.values())}. "
                    "Check permissions and restore them before rerunning."
                ) from error
            raise GenerationError(
                f"Could not write trade configs in '{layout.config_dir}' and reports in '{layout.report_dir}' ({error}). "
                "Existing output files were restored. Check write permissions, free space, and whether files are open "
                "in another application, or choose different --output-dir / --report-dir values."
            ) from error
    except OSError as error:
        raise GenerationError(
            f"Cannot prepare trade configs in '{layout.config_dir}' and reports in '{layout.report_dir}' ({error}). "
            "Check write permissions and free space, or choose different --output-dir / --report-dir values; "
            "existing output files were not changed."
        ) from error
    finally:
        if not keep_backups:
            for parent, stage in stages.items():
                # Only recursively remove each verified temporary directory created above.
                if stage.parent == parent.resolve() and stage.name.startswith(".cvt-stage-"):
                    shutil.rmtree(stage, ignore_errors=True)
    if ownership.legacy_root is not None:
        # rmdir removes empty directories only; unrelated legacy files are preserved.
        for directory in (ownership.legacy_root / LEGACY_CONFIG_DIR, ownership.legacy_root):
            try:
                attributes = directory.lstat()
                if not directory.is_symlink() and not getattr(attributes, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    directory.rmdir()
            except OSError:
                pass


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def single_line(value: object) -> str:
    return str(value).replace("\r", "\\r").replace("\n", "\\n")


def summary_text(summary: dict) -> str:
    """Render a readable report; its final filename list also preserves output ownership."""
    counts = summary["counts"]

    lines = [
        f"generator: {summary['generator']}",
        f"generator version: {summary['version']}",
        f"cvt source commit: {summary['cvt_source_commit']}",
        f"input csv: {single_line(summary['csv'])}",
        f"item registry: {single_line(summary['item_ids'])}",
        f"trade config directory: {single_line(summary['output_dir'])}",
        f"reports directory: {single_line(summary['report_dir'])}",
        f"max trades per level: {summary['max_trades']}",
        f"total rows: {counts['input_rows']}",
        f"generated trades: {counts['generated_trades']}",
        f"skipped rows: {counts['skipped_rows']}",
        f"ignored rows: {counts['ignored_rows']}",
        f"professions: {counts['professions']}",
        f"diagnostics: {counts['issues']}",
    ]
    for heading, values in (
        ("trades by profession:", summary["trades_by_profession"]),
        ("issues by code:", summary["issues_by_code"]),
    ):
        lines.extend(("", heading))
        lines.extend(f"  {name}: {count}" for name, count in sorted(values.items(), key=lambda entry: (-entry[1], entry[0])))
    lines.extend(("", GENERATED_FILES_SECTION))
    lines.extend(f"  {filename}" for filename in summary["generated_files"])
    return "\n".join(lines) + "\n"


def generate(
    csv_path: Path,
    item_ids_path: Path = DEFAULT_ITEM_IDS,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    max_trades: int = 2,
    report_dir: Path = DEFAULT_REPORT_DIR,
) -> dict:
    if isinstance(max_trades, bool) or not isinstance(max_trades, int) or not 1 <= max_trades <= INTEGER_MAX:
        raise GenerationError(f"--max-trades must be a whole number from 1 to {INTEGER_MAX}.")
    csv_path, item_ids_path, output_dir, report_dir = (
        Path(path).absolute() for path in (csv_path, item_ids_path, output_dir, report_dir)
    )
    layout = OutputLayout(output_dir, report_dir)
    registry = load_item_ids(item_ids_path)
    configs, issues, counts = convert_csv(csv_path, registry, max_trades)
    payloads = {
        f"{profession.split(':', 1)[1]}.json": json_bytes(configs[profession])
        for profession in sorted(configs)
    }
    report = io.StringIO(newline="")
    writer = csv.DictWriter(report, fieldnames=ISSUE_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(asdict(issue) for issue in issues)
    payloads["skipped_rows.csv"] = report.getvalue().encode("utf-8-sig")
    summary = {
        "generator": GENERATOR_NAME,
        "version": VERSION,
        "cvt_source_commit": CVT_SOURCE_COMMIT,
        "csv": str(csv_path.resolve()),
        "item_ids": str(item_ids_path.resolve()),
        "output_dir": str(output_dir.resolve()),
        "report_dir": str(report_dir.resolve()),
        "max_trades": max_trades,
        "counts": {**counts, "professions": len(configs), "issues": len(issues)},
        "issues_by_code": dict(sorted(Counter(issue.reason_code for issue in issues).items())),
        "trades_by_profession": {key: len(configs[key]["trades"]) for key in sorted(configs)},
        "generated_files": sorted([*payloads, SUMMARY_FILENAME]),
    }
    payloads[SUMMARY_FILENAME] = summary_text(summary).encode("utf-8")
    write_outputs(layout, payloads, {csv_path.resolve(), item_ids_path.resolve()})
    return summary


def positive_integer(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value) or not 1 <= int(value) <= INTEGER_MAX:
        raise argparse.ArgumentTypeError(f"must be a whole number from 1 to {INTEGER_MAX}")
    return int(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", type=Path, required=True, help="Input trade CSV (UTF-8, optional BOM).")
    parser.add_argument("--item-ids", type=Path, default=DEFAULT_ITEM_IDS, help=f"Required item ID JSON export (default: {DEFAULT_ITEM_IDS}).")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help=f"Trade JSON destination (default: {DEFAULT_OUTPUT_DIR}).")
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR, help=f"Summary and skipped-row report destination (default: {DEFAULT_REPORT_DIR}).")
    parser.add_argument("--max-trades", type=positive_integer, default=2, help="Trades selected per villager level (default: 2).")
    args = parser.parse_args(argv)
    try:
        summary = generate(args.csv, args.item_ids, args.output_dir, args.max_trades, args.report_dir)
    except GenerationError as error:
        # Backslash escaping keeps diagnostics readable on legacy Windows consoles.
        message = f"Error: {error}\n"
        encoding = sys.stderr.encoding or "utf-8"
        sys.stderr.write(message.encode(encoding, errors="backslashreplace").decode(encoding))
        return 1
    counts = summary["counts"]
    print(f"Generated {counts['generated_trades']} trades across {counts['professions']} professions; skipped {counts['skipped_rows']} rows; ignored {counts['ignored_rows']} empty scaffolds/rows.")
    encoding = sys.stdout.encoding or "utf-8"
    for label, directory in (("Trade JSONs", args.output_dir), ("Reports", args.report_dir)):
        print(f"{label}: {directory.absolute()}".encode(encoding, errors="backslashreplace").decode(encoding))
    print(f"See skipped_rows.csv for all issues and {SUMMARY_FILENAME} for counts and generated filenames.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
