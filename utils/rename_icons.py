#!/usr/bin/env python3
"""Rename Unturned icon files from <Name>_<ID>.png to <ID>.png and resize them.

Example:
    88_Yards_45128.png (512x1024) -> 45128.png (128x256)

By default:
  - Renames <Name>_<ID>.png to <ID>.png.
  - Deletes files with ID 0 (items/cosmetics without a numeric ID).
  - Resizes each renamed image by halving its dimensions twice (1/4 size).

Colliding target filenames are always skipped safely.

Usage:
    python utils/rename_icons.py --dry-run
    python utils/rename_icons.py
    python utils/rename_icons.py --dir assets/images/unturned-icons
    python utils/rename_icons.py --keep-zero
    python utils/rename_icons.py --skip-resize
    python utils/rename_icons.py --halves 2
"""

from __future__ import annotations

import argparse
import io
import os
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

DEFAULT_ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "images" / "unturned-icons"
ID_SUFFIX_RE = re.compile(r"_(\d+)$")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Rename icon files to just their trailing numeric ID "
            "(e.g. 88_Yards_45128.png -> 45128.png) and downscale them."
        )
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=DEFAULT_ICONS_DIR,
        help=f"Directory containing icon files (default: {DEFAULT_ICONS_DIR})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be changed without modifying any files.",
    )
    parser.add_argument(
        "--keep-zero",
        action="store_true",
        help="Keep files with ID 0 (e.g. *_0.png) instead of deleting them.",
    )
    parser.add_argument(
        "--skip-resize",
        action="store_true",
        help="Only rename files without resizing them.",
    )
    parser.add_argument(
        "--resize-existing",
        action="store_true",
        help="Also resize icons that are already named <ID>.png.",
    )
    parser.add_argument(
        "--halves",
        type=int,
        default=2,
        help="Number of times to halve width and height (default: 2 -> 1/4 size).",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print each individual rename, resize, skip, or delete action.",
    )
    return parser.parse_args()


def format_bytes(num_bytes: int) -> str:
    sign = "-" if num_bytes < 0 else ""
    value = float(abs(num_bytes))
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024.0 or unit == "GB":
            return f"{sign}{value:.2f} {unit}" if unit != "B" else f"{sign}{int(value)} B"
        value /= 1024.0
    return f"{sign}{value:.2f} GB"


def resize_image_in_place(
    path: Path, halves: int, dry_run: bool
) -> tuple[Path, tuple[int, int], tuple[int, int], int, int]:
    orig_bytes = path.stat().st_size
    with Image.open(path) as img:
        orig_size = img.size
        img_format = img.format or "PNG"
        resized = img
        for _ in range(halves):
            new_size = (max(1, resized.width // 2), max(1, resized.height // 2))
            resized = resized.resize(new_size, Image.Resampling.LANCZOS)

        if dry_run:
            buf = io.BytesIO()
            resized.save(buf, format=img_format)
            new_bytes = buf.tell()
        else:
            resized.save(path, format=img_format)
            new_bytes = path.stat().st_size

        return path, orig_size, resized.size, orig_bytes, new_bytes


def main() -> int:
    args = parse_args()
    icons_dir: Path = args.dir

    if args.halves < 1:
        print("Error: --halves must be at least 1", file=sys.stderr)
        return 1

    if not icons_dir.is_dir():
        print(f"Error: directory not found: {icons_dir}", file=sys.stderr)
        return 1

    files = sorted(p for p in icons_dir.iterdir() if p.is_file())

    already_named: list[Path] = []
    no_id: list[Path] = []
    zero_id: list[Path] = []
    planned: list[tuple[Path, Path]] = []

    for path in files:
        if path.stem.isdigit():
            already_named.append(path)
            continue

        match = ID_SUFFIX_RE.search(path.stem)
        if not match:
            no_id.append(path)
            continue

        item_id = match.group(1)
        if item_id == "0":
            zero_id.append(path)
            continue

        target = path.with_name(f"{item_id}{path.suffix}")
        planned.append((path, target))

    # Detect collisions among planned targets (case-insensitive for Windows)
    target_groups: dict[str, list[Path]] = defaultdict(list)
    for src, dst in planned:
        target_groups[dst.name.lower()].append(src)

    existing_names = {p.name.lower() for p in files}

    renamed_count = 0
    collision_count = 0
    deleted_count = 0
    to_resize: list[Path] = []

    for src, dst in planned:
        dst_key = dst.name.lower()
        if len(target_groups[dst_key]) > 1:
            collision_count += 1
            print(f"[SKIP collision] {src.name} -> {dst.name} (multiple files share this ID)")
            continue

        if dst_key in existing_names and src.name.lower() != dst_key:
            collision_count += 1
            print(f"[SKIP exists]    {src.name} -> {dst.name} (target already exists)")
            continue

        if args.verbose:
            action = "WOULD RENAME" if args.dry_run else "RENAME"
            print(f"[{action}] {src.name} -> {dst.name}")

        if not args.dry_run:
            src.rename(dst)
            to_resize.append(dst)
        else:
            to_resize.append(src)
        renamed_count += 1

    if args.resize_existing:
        to_resize.extend(already_named)

    deleted_bytes = 0
    if not args.keep_zero:
        for path in zero_id:
            deleted_bytes += path.stat().st_size
            if args.verbose:
                action = "WOULD DELETE" if args.dry_run else "DELETE"
                print(f"[{action}] {path.name}")
            if not args.dry_run:
                path.unlink()
            deleted_count += 1

    resized_count = 0
    resize_before_bytes = 0
    resize_after_bytes = 0
    if not args.skip_resize and to_resize:
        workers = min(8, os.cpu_count() or 4)
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(resize_image_in_place, path, args.halves, args.dry_run): path
                for path in to_resize
            }
            for future in as_completed(futures):
                path, orig_size, new_size, orig_bytes, new_bytes = future.result()
                resized_count += 1
                resize_before_bytes += orig_bytes
                resize_after_bytes += new_bytes
                if args.verbose:
                    action = "WOULD RESIZE" if args.dry_run else "RESIZE"
                    print(
                        f"[{action}] {path.name}: "
                        f"{orig_size[0]}x{orig_size[1]} -> {new_size[0]}x{new_size[1]} "
                        f"({format_bytes(orig_bytes)} -> {format_bytes(new_bytes)})"
                    )

    total_before_bytes = resize_before_bytes + deleted_bytes
    total_after_bytes = resize_after_bytes
    total_saved_bytes = total_before_bytes - total_after_bytes
    saved_pct = (total_saved_bytes / total_before_bytes * 100.0) if total_before_bytes > 0 else 0.0

    mode_label = " (dry run)" if args.dry_run else ""
    print(f"\nDone{mode_label} for: {icons_dir}")
    print(f"  Renamed:        {renamed_count}")
    if not args.skip_resize:
        resize_saved = resize_before_bytes - resize_after_bytes
        print(
            f"  Resized:        {resized_count} (halved {args.halves}x, "
            f"{format_bytes(resize_before_bytes)} -> {format_bytes(resize_after_bytes)}, "
            f"saved {format_bytes(resize_saved)})"
        )
    if not args.keep_zero:
        print(f"  Deleted (ID 0): {deleted_count} (saved {format_bytes(deleted_bytes)})")
    else:
        print(f"  Skipped (ID 0): {len(zero_id)}")
    print(f"  Already named:  {len(already_named)}")
    print(f"  No ID suffix:   {len(no_id)}")
    print(f"  Collisions:     {collision_count}")
    if total_before_bytes > 0:
        verb = "Would save" if args.dry_run else "Saved"
        print(
            f"  Total space:    {format_bytes(total_before_bytes)} -> {format_bytes(total_after_bytes)} "
            f"({verb} {format_bytes(total_saved_bytes)}, {saved_pct:.1f}%)"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
