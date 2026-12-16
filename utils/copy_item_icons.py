#!/usr/bin/env python3
"""Copy item icons from `*/Items/small` subfolders in `CCRP Icons` to `assets/images/unturned-item-icons`.

By default:
  - Scans all `Items/small` subdirectories under `CCRP Icons` (excludes `Vehicles/small` and `Official`).
  - Only copies numeric `<ID>` icon files (skips GUID-named icons).
  - Copies icon files into `assets/images/unturned-item-icons`.
  - Skips files that already exist in the destination (use `--overwrite` to replace them).

Usage:
    python utils/copy_item_icons.py --dry-run
    python utils/copy_item_icons.py
    python utils/copy_item_icons.py --overwrite
    python utils/copy_item_icons.py --include-guid --include-official
    python utils/copy_item_icons.py --source "CCRP Icons" --dest assets/images/unturned-item-icons
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_DIR = REPO_ROOT / "CCRP Icons"
DEFAULT_DEST_DIR = REPO_ROOT / "assets" / "images" / "unturned-item-icons"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Copy item icons from Items/small subfolders in CCRP Icons "
            "into assets/images/unturned-item-icons."
        )
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE_DIR,
        help=f"Source root directory containing mod icon folders (default: {DEFAULT_SOURCE_DIR})",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST_DIR,
        help=f"Destination directory for item icons (default: {DEFAULT_DEST_DIR})",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite files that already exist in the destination directory.",
    )
    parser.add_argument(
        "--include-guid",
        action="store_true",
        help="Also copy non-numeric (GUID-named) icon files.",
    )
    parser.add_argument(
        "--include-official",
        action="store_true",
        help="Also include the Official directory.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be copied without modifying any files.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print each individual copy or skip action.",
    )
    return parser.parse_args()


def format_bytes(num_bytes: int) -> str:
    value = float(abs(num_bytes))
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024.0 or unit == "GB":
            return f"{value:.2f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return f"{value:.2f} GB"


def find_item_small_dirs(source_dir: Path, include_official: bool) -> list[Path]:
    dirs: list[Path] = []
    for p in source_dir.rglob("small"):
        if not p.is_dir() or p.parent.name.lower() != "items":
            continue
        rel_parts = p.relative_to(source_dir).parts
        if not include_official and rel_parts and rel_parts[0].lower() == "official":
            continue
        dirs.append(p)
    return sorted(dirs)


def main() -> int:
    args = parse_args()
    source_dir: Path = args.source
    dest_dir: Path = args.dest

    if not source_dir.is_dir():
        print(f"Error: source directory not found: {source_dir}", file=sys.stderr)
        return 1

    small_dirs = find_item_small_dirs(source_dir, include_official=args.include_official)
    if not small_dirs:
        print(f"Error: no Items/small subfolders found under: {source_dir}", file=sys.stderr)
        return 1

    if not dest_dir.exists():
        if not args.dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)
        existing_names: set[str] = set()
    elif not dest_dir.is_dir():
        print(f"Error: destination path is not a directory: {dest_dir}", file=sys.stderr)
        return 1
    else:
        existing_names = {p.name.lower() for p in dest_dir.iterdir() if p.is_file()}

    copied_count = 0
    overwritten_count = 0
    skipped_exists_count = 0
    skipped_non_numeric_count = 0
    duplicate_source_count = 0
    copied_bytes = 0

    seen_in_source: dict[str, Path] = {}

    for small_dir in small_dirs:
        for src_file in sorted(p for p in small_dir.iterdir() if p.is_file()):
            if not args.include_guid and not src_file.stem.isdigit():
                skipped_non_numeric_count += 1
                if args.verbose:
                    print(f"[SKIP non-numeric] {src_file.relative_to(source_dir)}")
                continue

            name_key = src_file.name.lower()
            if name_key in seen_in_source:
                duplicate_source_count += 1
                if not args.overwrite:
                    if args.verbose:
                        print(
                            f"[SKIP duplicate] {src_file.relative_to(source_dir)} "
                            f"(already seen in {seen_in_source[name_key].relative_to(source_dir)})"
                        )
                    continue

            seen_in_source[name_key] = src_file
            dst_file = dest_dir / src_file.name
            already_exists = name_key in existing_names

            if already_exists and not args.overwrite:
                skipped_exists_count += 1
                if args.verbose:
                    print(f"[SKIP exists] {src_file.relative_to(source_dir)}")
                continue

            file_size = src_file.stat().st_size
            if args.verbose:
                if already_exists:
                    action = "WOULD OVERWRITE" if args.dry_run else "OVERWRITE"
                else:
                    action = "WOULD COPY" if args.dry_run else "COPY"
                print(f"[{action}] {src_file.relative_to(source_dir)} -> {dst_file.name}")

            if not args.dry_run:
                shutil.copy2(src_file, dst_file)

            existing_names.add(name_key)
            copied_bytes += file_size
            if already_exists:
                overwritten_count += 1
            else:
                copied_count += 1

    mode_label = " (dry run)" if args.dry_run else ""
    print(f"\nDone{mode_label}")
    print(f"  Source:             {source_dir}")
    print(f"  Destination:        {dest_dir}")
    print(f"  Folders scanned:    {len(small_dirs)}")
    print(f"  Copied (new):       {copied_count}")
    if args.overwrite:
        print(f"  Overwritten:        {overwritten_count}")
    else:
        print(f"  Skipped (exists):   {skipped_exists_count}")
    if not args.include_guid:
        print(f"  Skipped (GUID/etc): {skipped_non_numeric_count}")
    if duplicate_source_count:
        print(f"  Source duplicates:  {duplicate_source_count}")
    print(f"  Total size copied:  {format_bytes(copied_bytes)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
