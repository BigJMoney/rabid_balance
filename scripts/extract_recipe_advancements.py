"""Scan JARs and extract only recipe advancement directories."""

import argparse
import sys
import zipfile
from pathlib import Path, PurePosixPath


def is_recipe_advancement(member: zipfile.ZipInfo) -> bool:
    parts = PurePosixPath(member.filename).parts
    directories = parts if member.is_dir() else parts[:-1]
    return any(
        parent == "advancement" and child in {"recipe", "recipes"}
        for parent, child in zip(directories, directories[1:])
    )


def scan_jar(jar: Path) -> list[zipfile.ZipInfo]:
    # Reading the ZIP directory does not decompress any member data.
    with zipfile.ZipFile(jar) as archive:
        return [member for member in archive.infolist()
                if is_recipe_advancement(member)]


def extract_jar(jar: Path, output_dir: Path,
                members: list[zipfile.ZipInfo]) -> None:
    destination_root = output_dir / jar.stem
    file_count = sum(not member.is_dir() for member in members)
    copied = 0

    print(f"  Files: 0 / {file_count}", flush=True)
    with zipfile.ZipFile(jar) as archive:
        for member in members:
            archive.extract(member, destination_root)
            if not member.is_dir():
                copied += 1
                if sys.stdout.isatty():
                    print(f"\r  Files: {copied} / {file_count}",
                          end="", flush=True)
                elif copied == file_count or copied % 100 == 0:
                    print(f"  Files: {copied} / {file_count}", flush=True)
    if sys.stdout.isatty() and file_count:
        print()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target_dir", nargs="?", type=Path, default=Path.cwd(),
        help="Directory containing JAR files (default: current directory).",
    )
    args = parser.parse_args()
    target_dir = args.target_dir.resolve()
    if not target_dir.is_dir():
        parser.error(f"Not a directory: {target_dir}")

    # Output roots are inside the target directory, alongside the JARs.
    output_dir = target_dir
    jars = sorted(p for p in target_dir.iterdir()
                  if p.is_file() and p.suffix.lower() == ".jar")
    positives = []
    scan_failures = 0
    extraction_failures = 0
    errors = (OSError, ValueError, RuntimeError, NotImplementedError,
              zipfile.BadZipFile, zipfile.LargeZipFile, EOFError)

    print(f"Scanning {len(jars)} JAR(s)...", flush=True)
    for jar in jars:
        try:
            members = scan_jar(jar)
            if members:
                positives.append((jar, members))
        except errors as exc:
            print(f"  SCAN ERROR: {jar.name}: {exc}", file=sys.stderr, flush=True)
            scan_failures += 1

    print(f"\nScan complete:")
    print(f"  Total scanned: {len(jars)}")
    print(f"  Total positives: {len(positives)}")
    print(f"  Scan failures: {scan_failures}", flush=True)

    print("\nExtracting matching JARs...", flush=True)
    for index, (jar, members) in enumerate(positives, 1):
        print(f"[{index} / {len(positives)}] {jar.name}", flush=True)
        try:
            extract_jar(jar, output_dir, members)
        except errors as exc:
            print(f"\n  EXTRACTION ERROR: {jar.name}: {exc}",
                  file=sys.stderr, flush=True)
            extraction_failures += 1

    print(f"\nFinished: {len(positives) - extraction_failures} / "
          f"{len(positives)} positive JAR(s) extracted successfully.")
    print(f"Extraction failures: {extraction_failures}")
    return int(scan_failures + extraction_failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
