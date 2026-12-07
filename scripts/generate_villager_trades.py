"""Generate VillagersTradingPlus V2 profession definitions from a trade CSV.

Python 3.10+, standard library only. See docs/trade/README.md for the contract.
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


PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Project paths: edit these declarations to change the registry or destinations.
ITEM_IDS_PATH = PROJECT_ROOT / "docs/loot_docs/minecraft_item_ids.json"
OUTPUT_DIR = PROJECT_ROOT / "sourcelibs/rabid_balance/data/villagertradingplus/default_villager_trades"
REPORT_DIR = PROJECT_ROOT / "docs/trade"
GENERATOR_NAME = "generate_villager_trades"
VERSION = "2.0"
TARGET_MOD = "VillagersTradingPlus"
TARGET_VERSION = "1.1.1"
SOURCE_COMMIT = "eb1913f721dd9c0b7f349098d71f342ed164d6f8"
OWNERSHIP_FORMAT = "vtp-v1"
SUMMARY_FILENAME = "summary.txt"
ISSUES_FILENAME = "skipped_rows.csv"
REQUIRED_COLUMNS = (
    "profession", "trade_level", "buy", "reward", "type", "max_uses",
    "villager_experience", "price_multiplier",
)
TRADE_COLUMNS = ("buy", "reward", "max_uses", "villager_experience", "price_multiplier")
ENCHANTED_TYPES = frozenset(("sell_enchanted_tool", "sell_enchanted_book"))
TIERS = ("novice", "apprentice", "journeyman", "expert", "master")
PROFESSIONS = frozenset(
    "armorer butcher cartographer cleric farmer fisherman fletcher leatherworker "
    "librarian mason shepherd toolsmith weaponsmith".split()
)
PROFESSION_FILES = frozenset(f"{name}.json" for name in PROFESSIONS)
REPORT_FILES = frozenset((SUMMARY_FILENAME, ISSUES_FILENAME))
INTEGER_MAX = 2_147_483_647
FLOAT_MAX = 3.4028234663852886e38
RESOURCE_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")
ITEM_ID = r"(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+"
STACK = re.compile(
    rf"(?:(?P<count>[0-9]+)(?:\s*[-\u2013]\s*(?P<upper>[0-9]+))?\s+)?(?P<item>{ITEM_ID})\Z"
)
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
DEFERRED_ITEMS = {
    "minecraft:enchanted_book": "enchantments and native pricing",
    "minecraft:suspicious_stew": "stew effects",
    "minecraft:potion": "potion data",
    "minecraft:splash_potion": "potion data",
    "minecraft:lingering_potion": "potion data",
    "minecraft:tipped_arrow": "arrow effects",
    "minecraft:ominous_bottle": "ominous-bottle amplifier data",
    "minecraft:filled_map": "map destinations",
}


class GenerationError(Exception):
    """An expected failure with a corrective action suitable for CLI users."""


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


def full_id(value: str) -> str:
    return value if ":" in value else f"minecraft:{value}"


def absolute_path(value: Path) -> Path:
    return Path(os.path.abspath(value))


def read_dependency(path: Path, description: str, correction: str) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError, ValueError) as error:
        try:
            is_directory = path.is_dir()
        except (OSError, ValueError):
            is_directory = False
        if isinstance(error, FileNotFoundError):
            problem = "is missing"
        elif isinstance(error, UnicodeError):
            problem = "is not valid UTF-8 text"
        elif isinstance(error, IsADirectoryError) or is_directory:
            problem = "is a directory; a file is required"
        else:
            problem = f"cannot be read ({error})"
        raise GenerationError(
            f"The {description} '{path}' {problem}. {correction}; "
            "check its encoding and read permissions."
        ) from error


def load_item_ids(path: Path) -> set[str]:
    contents = read_dependency(path, "item registry", "restore the file or edit ITEM_IDS_PATH in generate_villager_trades.py")
    try:
        entries = json.loads(contents)
    except (ValueError, RecursionError) as error:
        raise GenerationError(
            f"The item registry '{path}' is empty or malformed JSON. "
            "Supply a nonempty JSON list of namespaced item IDs at ITEM_IDS_PATH in generate_villager_trades.py."
        ) from error
    if not isinstance(entries, list) or not entries:
        raise GenerationError(
            f"The item registry '{path}' must be a nonempty JSON list of item ID strings, "
            'such as ["minecraft:emerald"]. Fix the export or edit ITEM_IDS_PATH in generate_villager_trades.py.'
        )
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, str) or not RESOURCE_ID.fullmatch(entry):
            raise GenerationError(
                f"The item registry '{path}' has an invalid ID at entry {index}: {entry!r}. "
                "Use lowercase namespaced strings such as 'minecraft:coal'; fix the export or edit ITEM_IDS_PATH in generate_villager_trades.py."
            )
    return set(entries)


class RowValidator:
    def __init__(self, row: dict[str, str], row_number: int, registry: set[str]):
        self.row = row
        self.row_number = row_number
        self.registry = registry
        self.issues: list[Issue] = []

    def report(self, field: str, code: str, explanation: str, original: str | None = None) -> None:
        self.issues.append(Issue(
            self.row_number, self.row["profession"], self.row["trade_level"], field,
            self.row.get(field, "") if original is None else original, code, explanation,
        ))

    def integer(self, value: str, field: str, minimum: int) -> int | None:
        text = value.strip()
        # Bound the conversion too, including on interpreters with a digit-count limit.
        digits = text.lstrip("0") or "0"
        if not re.fullmatch(r"[0-9]+", text) or len(digits) > 10:
            number = None
        else:
            number = int(digits)
        if number is None or not minimum <= number <= INTEGER_MAX:
            self.report(field, "invalid_integer", f"Expected a whole number from {minimum} to {INTEGER_MAX}.")
            return None
        return number

    def registered_item(self, item_id: str, field: str) -> None:
        if item_id not in self.registry:
            self.report(field, "unknown_item", f"Item '{item_id}' is absent from the registry. Correct the source CSV or refresh the registry configured by ITEM_IDS_PATH.")
        if item_id == "minecraft:air":
            self.report(field, "empty_item", "Air cannot be used as a trade item.")

    def stack(self, expression: str, field: str, *, defer_features: bool = True) -> dict | None:
        text = expression.strip()
        if not text:
            self.report(field, "missing_item", "An item is required; use '[positive integer] item_id'.")
            return None

        base, annotation, _ = text.partition("(")
        if annotation:
            self.report(field, "unsupported_annotation", "Item annotations, variant groups and pair packs remain deferred.")
        match = STACK.fullmatch(base.strip())
        if match:
            candidate = match["item"]
        else:
            self.report(field, "malformed_item", "Cannot parse this entry; use an item ID with an optional positive integer count.")
            candidate = base.split()[-1] if base.split() else ""

        if re.fullmatch(ITEM_ID, candidate):
            item_id = full_id(candidate)
            self.registered_item(item_id, field)
            feature = DEFERRED_ITEMS.get(item_id)
            if item_id.startswith("minecraft:") and item_id not in self.registry:
                if candidate.split(":")[-1].startswith("enchanted_"):
                    feature = "enchantments and native pricing"
                elif candidate.split(":")[-1].startswith("dyed_"):
                    feature = "dyed equipment"
                elif candidate.endswith("_explorer_map"):
                    feature = "explorer maps"
            if feature and defer_features:
                explanation = ("Random enchantments require an explicit enchanted trade type and real item IDs. Explicit enchantments remain deferred."
                               if feature == "enchantments and native pricing"
                               else f"This entry requires {feature}, which this generator does not generate.")
                self.report(field, "unsupported_feature", explanation)
        else:
            item_id = None

        if not match:
            return None
        count = self.integer(match["count"] or "1", field, 1)
        if match["upper"] is not None:
            upper = self.integer(match["upper"], field, 1)
            if count is not None and upper is not None and upper < count:
                self.report(field, "reversed_range", "The range maximum is below its minimum.")
            self.report(field, "unsupported_range", "A fixed count is required. No quantity or equipment base price is inferred from pricing ranges.")
            return None
        return {"item": item_id, "count": count} if item_id is not None and count is not None else None

    def currency(self) -> dict | None:
        text = self.row["buy"].strip()
        if not text:
            self.report("buy", "missing_item", "A currency item ID is required for a random-book trade; for example, 'emerald'.")
            return None
        if not re.fullmatch(ITEM_ID, text):
            self.report("buy", "invalid_currency", "Use only a currency item ID, such as 'emerald' or 'example:coin'; quantities, ranges, multiple inputs and annotations are not allowed.")
            # Keep independently detectable item/quantity issues without accepting
            # a stack expression as the currency-only grammar.
            for part in text.split("+"):
                self.stack(part, "buy", defer_features=False)
            return None
        item_id = full_id(text)
        self.registered_item(item_id, "buy")
        return {"item": item_id}

    def common_stats(self) -> tuple[str, int | None, dict]:
        profession = full_id(self.row["profession"].strip())
        if profession not in {f"minecraft:{name}" for name in PROFESSIONS}:
            self.report("profession", "invalid_profession", "Use one of the 13 vanilla trading professions, with optional minecraft: namespace.")
        level = self.integer(self.row["trade_level"], "trade_level", 1)
        if level is not None and level > 5:
            self.report("trade_level", "invalid_trade_level", "Trade level must be from 1 to 5.")
        uses = self.integer(self.row["max_uses"], "max_uses", 1)
        experience = self.integer(self.row["villager_experience"], "villager_experience", 0)
        text = self.row["price_multiplier"].strip()
        multiplier = float(text) if DECIMAL.fullmatch(text) else math.nan
        if not math.isfinite(multiplier) or not 0 <= multiplier <= FLOAT_MAX:
            self.report("price_multiplier", "invalid_multiplier", "Expected a finite nonnegative number within Java float limits.")
        return profession, level, {
            "max_uses": uses,
            "villager_experience": experience,
            "price_multiplier": multiplier,
        }

    def item_trade(self, kind: str) -> dict:
        buy_parts = self.row["buy"].split("+")
        reward_parts = self.row["reward"].split("+")
        enchanted = kind == "sell_enchanted_tool"
        max_inputs = 1 if enchanted else 2
        if len(buy_parts) > max_inputs:
            self.report("buy", "too_many_inputs", "Enchanted equipment requires one base-cost stack." if enchanted else "A trade supports at most two input stacks.")
        if len(reward_parts) > 1:
            self.report("reward", "multiple_outputs", "A trade can give only one output stack; multiple-output anomalies are skipped.")
        inputs = [self.stack(part, "buy", defer_features=not enchanted) for part in buy_parts]
        rewards = [self.stack(part, "reward", defer_features=not enchanted) for part in reward_parts]
        if enchanted:
            return {"type": "villagertradingplus:sell_enchanted_tool", "basePriceIn": inputs[0], "sell": rewards[0]}
        trade = {"type": "villagertradingplus:buy_item" if len(inputs) == 1 else "villagertradingplus:multi_input"}
        if len(inputs) == 1:
            trade.update(buy=inputs[0], reward=rewards[0])
        else:
            trade.update(input_a=inputs[0], input_b=inputs[1], sell=rewards[0])
        return trade

    def validate(self) -> tuple[str, int | None, dict, list[Issue]]:
        profession, level, stats = self.common_stats()
        raw_kind = self.row["type"].strip()
        kind = raw_kind.removeprefix("villagertradingplus:")
        if raw_kind and kind not in ENCHANTED_TYPES:
            self.report("type", "unsupported_type", "Leave type empty for ordinary trades, or use sell_enchanted_tool / sell_enchanted_book (optionally prefixed with villagertradingplus:).")
        if kind == "sell_enchanted_book":
            trade = {"type": "villagertradingplus:sell_enchanted_book", "currency": self.currency()}
            for item_id in ("minecraft:book", "minecraft:enchanted_book"):
                self.registered_item(item_id, "type")
        else:
            trade = self.item_trade(kind)
        trade.update(stats)
        return profession, level, trade, self.issues


def convert_csv(path: Path, registry: set[str]) -> tuple[dict, list[Issue], dict]:
    contents = read_dependency(path, "trade CSV", "supply the correct file with --csv PATH")
    reader = csv.reader(io.StringIO(contents, newline=""), strict=True)
    documents: dict[str, dict] = {}
    issues: list[Issue] = []
    counts = dict(input_rows=0, generated_trades=0, skipped_rows=0, ignored_rows=0)
    try:
        header = next(reader, None)
        if header is None:
            raise GenerationError(f"The CSV '{path}' is empty. Supply a header and data rows with --csv PATH.")
        header = [name.strip() for name in header]
        if len(header) != len(set(header)):
            raise GenerationError(f"The CSV '{path}' contains duplicate headers. Give each header a unique name and re-export it.")
        missing = [name for name in REQUIRED_COLUMNS if name not in header]
        if missing:
            raise GenerationError(f"The CSV '{path}' is missing required headers: {', '.join(missing)}. Supply the new CSV format with --csv PATH.")
        for row_number, values in enumerate(reader, 2):
            counts["input_rows"] += 1
            row = {name: values[index] if index < len(values) else "" for index, name in enumerate(header)}
            if not values or (len(values) == len(header) and not any(row[name].strip() for name in TRADE_COLUMNS)):
                counts["ignored_rows"] += 1
                continue
            validator = RowValidator(row, row_number, registry)
            if len(values) != len(header):
                validator.report("row", "column_count", f"Expected {len(header)} CSV cells, found {len(values)}. Check missing cells, extra commas and quoting.", json.dumps(values, ensure_ascii=False))
            profession, level, trade, row_issues = validator.validate()
            if row_issues:
                issues.extend(row_issues)
                counts["skipped_rows"] += 1
                continue
            document = documents.setdefault(profession, {"profession": profession, "trades": {tier: [] for tier in TIERS}})
            document["trades"][TIERS[level - 1]].append(trade)
            counts["generated_trades"] += 1
    except csv.Error as error:
        raise GenerationError(f"The CSV '{path}' has unrecoverable formatting near physical line {reader.line_num}: {error}. Fix the quoting or re-export the CSV; outputs were not changed.") from error
    if not counts["input_rows"]:
        raise GenerationError(f"The CSV '{path}' has a header but no data rows. Supply a populated export with --csv PATH.")
    return documents, issues, counts


def check_directory(path: Path) -> None:
    for candidate in (*reversed(path.parents), path):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
            raise GenerationError(f"Output path '{candidate}' is a link or junction. Choose regular directories by editing OUTPUT_DIR / REPORT_DIR in generate_villager_trades.py.")
        if not stat.S_ISDIR(info.st_mode):
            raise GenerationError(f"Output parent '{candidate}' is not a directory. Move the conflicting file or select another output/report directory.")


def check_file(path: Path) -> None:
    check_directory(path.parent)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise GenerationError(f"Output '{path}' is not a regular file (links/junctions are not allowed). Move it or select another output/report directory.")


@dataclass(frozen=True)
class OutputLayout:
    trade_dir: Path
    report_dir: Path

    def destination(self, filename: str) -> Path:
        if filename in PROFESSION_FILES:
            return self.trade_dir / filename
        if filename in REPORT_FILES:
            return self.report_dir / filename
        raise GenerationError(f"Unsafe or unknown owned filename {filename!r}. Restore summary.txt or use a fresh REPORT_DIR in generate_villager_trades.py.")


def one_line(value: object) -> str:
    return str(value).replace("\r", "\\r").replace("\n", "\\n")


def read_ownership(layout: OutputLayout) -> set[Path]:
    summary = layout.report_dir / SUMMARY_FILENAME
    check_file(summary)
    if not summary.exists():
        # Recognize the former JSON report without adopting or migrating its files.
        legacy = layout.report_dir / "summary.json"
        if legacy.is_file():
            try:
                data = json.loads(legacy.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError, UnicodeError, RecursionError):
                data = None
            if isinstance(data, dict) and data.get("generator") == GENERATOR_NAME:
                raise GenerationError(f"Legacy CVT report '{legacy}' was found. Archive the old reports or choose a fresh REPORT_DIR in generate_villager_trades.py; CVT outputs are not migrated.")
        return set()
    lines = summary.read_text(encoding="utf-8-sig").splitlines()
    if any(line.startswith("cvt source commit:") for line in lines):
        raise GenerationError(f"Legacy CVT report '{summary}' was found. Archive the old reports or choose a fresh REPORT_DIR in generate_villager_trades.py; CVT outputs are not migrated.")
    required = (
        f"generator: {GENERATOR_NAME}", f"ownership format: {OWNERSHIP_FORMAT}",
        f"target mod: {TARGET_MOD}",
        f"trade definitions directory: {one_line(layout.trade_dir)}",
        f"reports directory: {one_line(layout.report_dir)}",
    )
    for entry in required:
        label = entry.split(":", 1)[0] + ":"
        if [line for line in lines if line.startswith(label)] != [entry]:
            raise GenerationError(f"Ownership report '{summary}' is invalid or describes different output directories/backend. Restore its matching VTP summary or choose a fresh REPORT_DIR in generate_villager_trades.py.")
    marker = "generated files:"
    if not lines or lines[0] != required[0] or lines.count(marker) != 1:
        raise GenerationError(f"Ownership report '{summary}' has an invalid generated-files section. Restore it or choose a fresh REPORT_DIR in generate_villager_trades.py.")
    entries = [line for line in lines[lines.index(marker) + 1:] if line]
    if not entries or any(not line.startswith("  ") for line in entries):
        raise GenerationError(f"Ownership report '{summary}' has malformed filenames. Restore it or choose a fresh REPORT_DIR in generate_villager_trades.py.")
    names = [line[2:] for line in entries]
    if len(names) != len(set(names)) or not REPORT_FILES.issubset(names):
        raise GenerationError(f"Ownership report '{summary}' has missing or duplicate owned files. Restore it or choose a fresh REPORT_DIR in generate_villager_trades.py.")
    return {layout.destination(name) for name in names}


def commit_outputs(layout: OutputLayout, payloads: dict[str, bytes], inputs: set[Path]) -> None:
    """Commit both destinations together, retaining originals if rollback fails."""
    workspaces: dict[Path, Path] = {}
    created_dirs: list[Path] = []
    retain_backups = False
    succeeded = False
    active_path = layout.report_dir / SUMMARY_FILENAME
    try:
        check_directory(layout.trade_dir)
        check_directory(layout.report_dir)
        owned = read_ownership(layout)
        destinations = {layout.destination(name): contents for name, contents in payloads.items()}
        for path in sorted(owned | destinations.keys()):
            active_path = path
            check_file(path)
            if path.resolve() in inputs:
                raise GenerationError(f"Output '{path}' would replace an input file. Select OUTPUT_DIR / REPORT_DIR in generate_villager_trades.py.")
            if path.exists() and path in destinations and path not in owned:
                raise GenerationError(f"Output '{path}' already exists and is not generator-owned. Preserve it and select another output/report directory, or restore its matching VTP summary.")

        for parent in sorted({path.parent for path in destinations} | {path.parent for path in owned if path.exists()}):
            active_path = parent
            missing = []
            candidate = parent
            while not candidate.exists():
                missing.append(candidate)
                candidate = candidate.parent
            for directory in reversed(missing):
                directory.mkdir()
                created_dirs.append(directory)
            workspace = Path(tempfile.mkdtemp(prefix=".vtp-write-", dir=parent)).resolve()
            if workspace.parent != parent or not workspace.name.startswith(".vtp-write-"):
                raise GenerationError(f"Unexpected temporary output path '{workspace}'. Existing outputs were not changed.")
            workspaces[parent] = workspace
        originals: dict[Path, Path] = {}
        staged: dict[Path, Path] = {}
        for path, contents in sorted(destinations.items()):
            active_path = path
            temporary = workspaces[path.parent] / "new" / path.name
            temporary.parent.mkdir(exist_ok=True)
            temporary.write_bytes(contents)
            staged[path] = temporary
        for path in sorted(owned | destinations.keys()):
            active_path = path
            if path.exists():
                backup = workspaces[path.parent] / "original" / path.name
                backup.parent.mkdir(exist_ok=True)
                shutil.copy2(path, backup)
                originals[path] = backup

        changed: list[Path] = []
        summary = layout.report_dir / SUMMARY_FILENAME
        try:
            for path in sorted(destinations.keys() - {summary}):
                active_path = path
                os.replace(staged[path], path)
                changed.append(path)
            for path in sorted(owned - destinations.keys()):
                active_path = path
                if path.exists():
                    path.unlink()
                    changed.append(path)
            active_path = summary
            os.replace(staged[summary], summary)
            changed.append(summary)
        except OSError as error:
            failed_path = active_path
            restoration_errors = []
            for path in reversed(changed):
                try:
                    if path in originals:
                        os.replace(originals[path], path)
                    else:
                        path.unlink(missing_ok=True)
                except OSError as restoration_error:
                    restoration_errors.append(f"{path}: {restoration_error}")
            if restoration_errors:
                retain_backups = True
                folders = ", ".join(str(folder / "original") for folder in workspaces.values())
                raise GenerationError(f"Could not commit '{failed_path}' ({error}); some originals could not be restored. Backups remain in {folders}. Restore them before rerunning. Details: {'; '.join(restoration_errors)}") from error
            raise GenerationError(f"Could not commit '{failed_path}' ({error}). Existing output files were restored. Check write permissions, free space and open files, or choose OUTPUT_DIR / REPORT_DIR in generate_villager_trades.py.") from error
        succeeded = True
    except (OSError, UnicodeError, ValueError) as error:
        raise GenerationError(f"Cannot prepare output '{active_path}' ({error}). Existing output files were not changed. Check permissions, free space and open files, or choose OUTPUT_DIR / REPORT_DIR in generate_villager_trades.py.") from error
    finally:
        if not retain_backups:
            for parent, workspace in workspaces.items():
                # Delete only verified temporary directories created by this invocation.
                if workspace.parent == parent and workspace.name.startswith(".vtp-write-") and not workspace.is_symlink():
                    shutil.rmtree(workspace, ignore_errors=True)
            if not succeeded:
                for directory in reversed(created_dirs):
                    try:
                        directory.rmdir()
                    except OSError:
                        pass


def encode_json(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def render_summary(summary: dict) -> str:
    labels = (
        ("generator", GENERATOR_NAME), ("generator version", VERSION),
        ("ownership format", OWNERSHIP_FORMAT), ("target mod", TARGET_MOD),
        ("target mod version", TARGET_VERSION), ("minecraft version", "1.21.1"),
        ("vtp source commit", SOURCE_COMMIT), ("input csv", summary["csv"]),
        ("item registry", summary["item_ids"]),
        ("trade definitions directory", summary["output_dir"]), ("reports directory", summary["report_dir"]),
        ("total rows", summary["counts"]["input_rows"]),
        ("generated trades", summary["counts"]["generated_trades"]),
        ("skipped rows", summary["counts"]["skipped_rows"]),
        ("ignored rows", summary["counts"]["ignored_rows"]),
        ("professions", summary["counts"]["professions"]), ("diagnostics", summary["counts"]["issues"]),
    )
    lines = [f"{label}: {one_line(value)}" for label, value in labels]
    for title, totals in (("trades by profession", summary["trades_by_profession"]), ("issues by code", summary["issues_by_code"])):
        lines.extend(("", f"{title}:"))
        lines.extend(f"  {name}: {count}" for name, count in sorted(totals.items(), key=lambda entry: (-entry[1], entry[0])))
    lines.extend(("", "generated files:"))
    lines.extend(f"  {name}" for name in summary["generated_files"])
    return "\n".join(lines) + "\n"


def generate(csv_path: Path, item_ids_path: Path | None = None, output_dir: Path | None = None,
             report_dir: Path | None = None) -> dict:
    item_ids_path = ITEM_IDS_PATH if item_ids_path is None else item_ids_path
    output_dir = OUTPUT_DIR if output_dir is None else output_dir
    report_dir = REPORT_DIR if report_dir is None else report_dir
    csv_path, item_ids_path, output_dir, report_dir = map(absolute_path, (csv_path, item_ids_path, output_dir, report_dir))
    registry = load_item_ids(item_ids_path)
    documents, issues, counts = convert_csv(csv_path, registry)
    payloads = {f"{profession.split(':')[1]}.json": encode_json(documents[profession]) for profession in sorted(documents)}
    report = io.StringIO(newline="")
    writer = csv.DictWriter(report, fieldnames=ISSUE_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(asdict(issue) for issue in issues)
    payloads[ISSUES_FILENAME] = report.getvalue().encode("utf-8-sig")
    summary = {
        "generator": GENERATOR_NAME, "version": VERSION, "target_mod": TARGET_MOD,
        "target_version": TARGET_VERSION, "source_commit": SOURCE_COMMIT,
        "csv": str(csv_path.resolve()), "item_ids": str(item_ids_path.resolve()),
        "output_dir": str(output_dir), "report_dir": str(report_dir),
        "counts": {**counts, "professions": len(documents), "issues": len(issues)},
        "trades_by_profession": {name: sum(map(len, documents[name]["trades"].values())) for name in sorted(documents)},
        "issues_by_code": dict(sorted(Counter(issue.reason_code for issue in issues).items())),
        "generated_files": sorted((*payloads, SUMMARY_FILENAME)),
    }
    payloads[SUMMARY_FILENAME] = render_summary(summary).encode("utf-8")
    commit_outputs(OutputLayout(output_dir, report_dir), payloads, {csv_path.resolve(), item_ids_path.resolve()})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True, help="Required trade CSV, UTF-8 with optional BOM.")
    args = parser.parse_args(argv)
    try:
        summary = generate(args.csv)
    except GenerationError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    counts = summary["counts"]
    print(f"Generated {counts['generated_trades']} trades across {counts['professions']} professions; skipped {counts['skipped_rows']} rows; ignored {counts['ignored_rows']} scaffolds.")
    print(f"Trade JSONs: {summary['output_dir']}")
    print(f"Reports: {summary['report_dir']} ({ISSUES_FILENAME}, {SUMMARY_FILENAME})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
