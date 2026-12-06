#!/usr/bin/env python3
"""Scan a local Unturned installation's Bundles and generate Markdown ID docs.

Based on utils/scan_mod_ids.py, this script scans the vanilla Unturned game
files (default: C:\\Program Files (x86)\\Steam\\steamapps\\common\\Unturned)
for asset IDs, types, and English names, and writes formatted Markdown tables.
By default it scans only Items and Vehicles; pass --all to include all bundle
categories (Objects, Spawns, Effects, NPCs, etc.).

Usage:
    python utils/scan_unturned_ids.py
    python utils/scan_unturned_ids.py --all
    python utils/scan_unturned_ids.py --unturned-dir "D:\\SteamLibrary\\steamapps\\common\\Unturned"
    python utils/scan_unturned_ids.py --split --output other-info/unturned-ids --clean
    python utils/scan_unturned_ids.py --include-maps
    python utils/scan_unturned_ids.py --all --exclude-types Spawn,Effect,Small,Medium,Large,Decal,Resource
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

DEFAULT_UNTURNED_DIR = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Unturned")
DEFAULT_EXCLUDED_TYPES = {"Box", "Key"}

SKIP_FILENAMES = {
    "english.dat", "masterbundle.dat", "level.dat", "config.dat", "status.dat",
    "lighting.dat", "weather.dat", "roads.dat", "paths.dat", "foliage.dat",
    "objects.dat", "trees.dat", "spawns.dat", "items.dat", "vehicles.dat",
    "zombies.dat", "animals.dat", "players.dat", "flags.dat", "bounds.dat",
    "ambience.dat", "heightmap.dat", "materials.dat", "details.dat", "resources.dat",
    "camera.dat", "height.dat", "heights.dat", "nodes.dat", "buildables.dat",
    "visibility.dat", "fauna.dat", "jars.dat", "flags_data.dat",
}

LOCALIZATION_FILENAMES = {
    "russian.dat", "german.dat", "french.dat", "spanish.dat", "polish.dat",
    "chinese.dat", "japanese.dat", "korean.dat", "portuguese.dat",
    "italian.dat", "turkish.dat", "ukrainian.dat",
}

TYPE_LABELS = {
    "Vehicle": "Vehicles",
    "Vehicle_Paint_Tool": "Vehicle Paint Tools",
    "Vehicle_Lockpick_Tool": "Vehicle Lockpick Tools",
    "Vehicle_Repair_Tool": "Vehicle Repair Tools",
    "Gun": "Guns",
    "Magazine": "Magazines",
    "Sight": "Sights",
    "Barrel": "Barrels",
    "Grip": "Grips",
    "Tactical": "Tactical Attachments",
    "Melee": "Melee Weapons",
    "Throwable": "Throwables",
    "Charge": "Charges",
    "Detonator": "Detonators",
    "Shirt": "Shirts",
    "Pants": "Pants",
    "Hat": "Hats",
    "Mask": "Masks",
    "Glasses": "Glasses",
    "Vest": "Vests",
    "Backpack": "Backpacks",
    "Food": "Food",
    "Water": "Drinks & Water",
    "Medical": "Medical",
    "Farm": "Farming & Seeds",
    "Barricade": "Barricades",
    "Storage": "Storage",
    "Structure": "Structures",
    "Tank": "Tanks",
    "Generator": "Generators",
    "Beacon": "Beacons",
    "Sentry": "Sentries",
    "Trap": "Traps",
    "Library": "Libraries",
    "Oil_Pump": "Oil Pumps",
    "Supply": "Supplies",
    "Tool": "Tools",
    "Tool_Key": "Keys",
    "Map": "Maps",
    "Compass": "Compasses",
    "Fuel": "Fuel",
    "Optic": "Optics",
    "Refill": "Refills",
    "Fisher": "Fishing Rods",
    "Cloud": "Parachutes & Gliders",
    "Arrest_Start": "Arrest Tools",
    "Arrest_End": "Arrest Release Tools",
    "Filter": "Filters",
    "Tire": "Tires",
    "Battery": "Batteries",
    "Box": "Boxes",
    "Key": "Keys",
    "Grower": "Growers",
    "Animal": "Animals",
    "Small": "Objects (Small)",
    "Medium": "Objects (Medium)",
    "Large": "Objects (Large)",
    "Decal": "Decals",
    "NPC": "NPCs",
    "Dialogue": "Dialogues",
    "Quest": "Quests",
    "Vendor": "Vendors",
    "Effect": "Effects",
    "Spawn": "Spawn Tables",
    "Resource": "Resources",
}

TYPE_ORDER = [
    "Vehicle", "Vehicle_Paint_Tool", "Vehicle_Lockpick_Tool", "Vehicle_Repair_Tool",
    "Gun", "Magazine", "Sight", "Barrel", "Grip", "Tactical", "Melee", "Throwable", "Charge", "Detonator",
    "Hat", "Mask", "Glasses", "Shirt", "Pants", "Vest", "Backpack",
    "Food", "Water", "Medical", "Farm", "Grower",
    "Barricade", "Storage", "Structure", "Tank", "Generator", "Sentry", "Trap", "Beacon", "Library", "Oil_Pump",
    "Supply", "Tool", "Fuel", "Refill", "Filter", "Tire", "Battery", "Optic", "Fisher", "Compass", "Map",
    "Cloud", "Arrest_Start", "Arrest_End",
    "Animal", "Small", "Medium", "Large", "Decal", "Resource", "NPC", "Dialogue", "Quest", "Vendor", "Effect", "Spawn",
]


def slugify_title(title: str, fallback: str) -> str:
    cleaned = re.sub(r"\[[^\]]*\]", " ", title)
    cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
    cleaned = cleaned.replace("'", "").replace("\u2019", "")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", cleaned).strip("-").lower()
    return slug or fallback


def type_sort_key(asset_type: str) -> tuple[int, int, str]:
    try:
        return (0, TYPE_ORDER.index(asset_type), asset_type)
    except ValueError:
        return (1, 999, asset_type)


def parse_english_name(folder: Path) -> str | None:
    eng_path = folder / "English.dat"
    if not eng_path.is_file():
        for entry in folder.iterdir():
            if entry.is_file() and entry.name.lower() == "english.dat":
                eng_path = entry
                break
        else:
            return None

    try:
        with eng_path.open("r", encoding="utf-8-sig", errors="replace") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("//"):
                    continue
                m = re.match(r'^"?Name"?\s+(.+)$', line)
                if m:
                    val = m.group(1).strip()
                    if len(val) >= 2 and val.startswith('"') and val.endswith('"'):
                        val = val[1:-1]
                    return val.strip()
    except OSError:
        return None
    return None


METADATA_TYPE_MAP = {
    "SDG.Unturned.VehicleAsset": "Vehicle",
    "SDG.Unturned.VehicleRedirectorAsset": "Vehicle",
    "VehicleRedirector": "Vehicle",
    "Vehicle_Redirector": "Vehicle",
}


def normalize_asset_type(raw_type: str) -> str:
    val = raw_type.strip().strip('"')
    if val in METADATA_TYPE_MAP:
        return METADATA_TYPE_MAP[val]
    if "," not in val and "." not in val:
        return val
    # Assembly-qualified type name, e.g.:
    #   SDG.Unturned.VehicleRedirectorAsset, Assembly-CSharp, Version=0.0.0.0, ...
    cls_name = val.split(",", 1)[0].strip()
    if cls_name in METADATA_TYPE_MAP:
        return METADATA_TYPE_MAP[cls_name]
    short = cls_name.rsplit(".", 1)[-1]
    if short.endswith("Asset") and len(short) > 5:
        short = short[:-5]
    return METADATA_TYPE_MAP.get(short, short or "Unknown")


def parse_asset_dat(filepath: Path) -> tuple[int | None, str | None]:
    try:
        with filepath.open("r", encoding="utf-8-sig", errors="replace") as f:
            raw_lines = f.readlines()
    except OSError:
        return None, None

    asset_id: int | None = None
    asset_type: str | None = None
    metadata_type: str | None = None
    block_stack: list[str] = []
    prev_token: str | None = None

    for raw in raw_lines:
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        if line == "{":
            block_stack.append(prev_token or "")
            prev_token = None
            continue
        if line == "}":
            if block_stack:
                block_stack.pop()
            prev_token = None
            continue
        if line.endswith("{"):
            block_stack.append(line[:-1].strip().strip('"'))
            prev_token = None
            continue

        in_valid_scope = (len(block_stack) == 0) or (
            len(block_stack) == 1 and block_stack[0].lower() == "asset"
        )
        in_metadata_scope = len(block_stack) == 1 and block_stack[0].lower() == "metadata"

        if in_valid_scope:
            m_id = re.match(r'^"?ID"?\s+"?(\d+)"?(?:\s*//.*)?$', line)
            if m_id and asset_id is None:
                asset_id = int(m_id.group(1))
            m_type = re.match(r'^"?Type"?\s+(.+?)(?:\s*//.*)?$', line)
            if m_type and asset_type is None:
                asset_type = normalize_asset_type(m_type.group(1))
        elif in_metadata_scope and metadata_type is None:
            m_meta_type = re.match(r'^"?Type"?\s+(.+?)(?:\s*//.*)?$', line)
            if m_meta_type:
                metadata_type = normalize_asset_type(m_meta_type.group(1))

        prev_token = line.strip('"')

    return asset_id, asset_type or metadata_type


def escape_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", "").replace("\n", " ").strip()


def heading_anchor(heading_text: str) -> str:
    slug = heading_text.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = slug.replace(" ", "-")
    return slug


def scan_directory(base_dir: Path, exclude_types: set[str] | None = None) -> list[dict]:
    assets: list[dict] = []
    excluded = {t.lower() for t in (exclude_types or set())}

    for root_str, _dirs, files in os.walk(base_dir):
        root = Path(root_str)
        rel_parts = {p.lower() for p in root.relative_to(base_dir).parts}
        if rel_parts & {"editor", "environment", "terrain"}:
            continue

        dat_files = [
            fn for fn in files
            if fn.lower().endswith((".dat", ".asset"))
            and fn.lower() not in SKIP_FILENAMES
            and fn.lower() not in LOCALIZATION_FILENAMES
            and not fn.lower().startswith("navigation_")
        ]
        if not dat_files:
            continue

        eng_name = parse_english_name(root)
        for fn in dat_files:
            full_path = root / fn
            asset_id, asset_type = parse_asset_dat(full_path)
            if asset_id is None:
                continue
            resolved_type = asset_type or "Unknown"
            if resolved_type.lower() in excluded:
                continue
            name = eng_name if eng_name else Path(fn).stem.replace("_", " ")
            assets.append({
                "id": asset_id,
                "type": resolved_type,
                "name": name,
            })

    return assets


def write_markdown(
    out_path: Path,
    title: str,
    source_label: str,
    assets: list[dict],
    metadata_header: bool = False,
) -> None:
    by_type: dict[str, list[dict]] = defaultdict(list)
    for asset in assets:
        by_type[asset["type"]].append(asset)

    for t in by_type:
        by_type[t].sort(key=lambda x: (x["id"], x["name"].lower()))

    if metadata_header:
        lines = [
            f"# {title}",
            "",
            f"- **Source:** `{source_label}`",
            f"- **Total IDs:** {len(assets)}",
            "",
        ]
    else:
        lines = [
            "# Cable Creative Roleplay | Unturned Item & Vehicle IDs",
            "",
            "*If you have any suggestions for this document, please let us know on Discord!*",
            "",
            "Browse all item and vehicle IDs from vanilla Unturned.",
            "",
        ]

    sorted_types = sorted(by_type.keys(), key=type_sort_key)

    if sorted_types:
        lines.append("## Sections")
        lines.append("")
        for t in sorted_types:
            items = by_type[t]
            heading_text = f"{TYPE_LABELS.get(t, t.replace('_', ' '))} ({len(items)})"
            lines.append(f"- [{heading_text}](#{heading_anchor(heading_text)})")
        lines.append("")

    for t in sorted_types:
        items = by_type[t]
        heading = TYPE_LABELS.get(t, t.replace("_", " "))
        lines.append(f"## {heading} ({len(items)})")
        lines.append("")
        lines.append("| ID | Name |")
        lines.append("| --- | --- |")
        for item in items:
            lines.append(f"| {item['id']} | {escape_md(item['name'])} |")
        lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")


def collect_scan_targets(
    unturned_dir: Path,
    include_maps: bool,
    split: bool,
    items_and_vehicles: bool = True,
) -> list[tuple[str, str, Path]]:
    """Return list of (title, source_label, directory_path) targets to scan."""
    bundles_dir = unturned_dir / "Bundles"
    if not bundles_dir.is_dir():
        raise FileNotFoundError(f"Unturned Bundles directory not found: {bundles_dir}")

    allowed_folders = {"items", "vehicles"}
    targets: list[tuple[str, str, Path]] = []

    if items_and_vehicles:
        for child in sorted(bundles_dir.iterdir(), key=lambda p: p.name.lower()):
            if child.is_dir() and child.name.lower() in allowed_folders:
                targets.append((f"Unturned - {child.name}", f"Bundles/{child.name}", child))
    elif split:
        for child in sorted(bundles_dir.iterdir(), key=lambda p: p.name.lower()):
            if child.is_dir():
                targets.append((f"Unturned - {child.name}", f"Bundles/{child.name}", child))
    else:
        targets.append(("Unturned (Vanilla)", "Bundles", bundles_dir))

    if include_maps:
        maps_dir = unturned_dir / "Maps"
        if maps_dir.is_dir():
            for map_dir in sorted(maps_dir.iterdir(), key=lambda p: p.name.lower()):
                map_bundles = map_dir / "Bundles"
                if not map_bundles.is_dir():
                    continue
                if items_and_vehicles:
                    for child in sorted(map_bundles.iterdir(), key=lambda p: p.name.lower()):
                        if child.is_dir() and child.name.lower() in allowed_folders:
                            targets.append((
                                f"Unturned Map - {map_dir.name} ({child.name})",
                                f"Maps/{map_dir.name}/Bundles/{child.name}",
                                child,
                            ))
                else:
                    targets.append((f"Unturned Map - {map_dir.name}", f"Maps/{map_dir.name}/Bundles", map_bundles))

    return targets


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent

    parser = argparse.ArgumentParser(
        description="Scan a local Unturned installation and generate Markdown ID docs."
    )
    parser.add_argument(
        "--unturned-dir",
        type=Path,
        default=DEFAULT_UNTURNED_DIR,
        help=f"Path to the Unturned installation directory (default: {DEFAULT_UNTURNED_DIR})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help=(
            "Output Markdown file path (default: other-info/unturned-ids.md), "
            "or output directory when --split is set (default: other-info/unturned-ids)"
        ),
    )
    parser.add_argument(
        "--split",
        action="store_true",
        help="Write one Markdown file per top-level Bundles subfolder (and per map if --include-maps is set)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Scan all Bundles subfolders instead of only Items and Vehicles",
    )
    parser.add_argument(
        "--include-maps",
        action="store_true",
        help="Also scan Maps/*/Bundles in the Unturned installation",
    )
    parser.add_argument(
        "--exclude-types",
        default=None,
        help=(
            "Comma-separated list of asset types to skip "
            "(default: Box,Key when scanning Items and Vehicles; pass --exclude-types \"\" to include them)"
        ),
    )
    parser.add_argument(
        "--metadata-header",
        action="store_true",
        help="Use the original title/Source/Total IDs header instead of the Cable Creative Roleplay header",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="When --split is used, remove .md files in the output directory not generated on this run",
    )
    args = parser.parse_args()

    if not args.unturned_dir.is_dir():
        print(f"ERROR: Unturned directory not found: {args.unturned_dir}", file=sys.stderr)
        return 1

    if args.exclude_types is None:
        exclude_types = set() if args.all else set(DEFAULT_EXCLUDED_TYPES)
    else:
        exclude_types = {t.strip() for t in args.exclude_types.split(",") if t.strip()}

    try:
        targets = collect_scan_targets(
            args.unturned_dir,
            args.include_maps,
            args.split,
            items_and_vehicles=not args.all,
        )
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.split:
        out_dir = args.output if args.output is not None else (repo_root / "other-info" / "unturned-ids")
        out_dir.mkdir(parents=True, exist_ok=True)
        used_slugs: set[str] = set()
        written_files: set[Path] = set()
        total_ids = 0

        print(f"Scanning Unturned installation at {args.unturned_dir}...")
        for title, source_label, target_dir in targets:
            assets = scan_directory(target_dir, exclude_types)
            if not assets:
                continue

            slug = slugify_title(source_label.replace("/", "-"), target_dir.name.lower())
            if slug.startswith("bundles-"):
                slug = slug[len("bundles-"):]
            if slug in used_slugs:
                i = 2
                while f"{slug}-{i}" in used_slugs:
                    i += 1
                slug = f"{slug}-{i}"
            used_slugs.add(slug)

            out_path = out_dir / f"{slug}.md"
            write_markdown(out_path, title, source_label, assets, metadata_header=args.metadata_header)
            written_files.add(out_path.resolve())
            total_ids += len(assets)
            print(f"  {out_path.name:36s} | {len(assets):4d} IDs | {source_label}")

        if args.clean:
            for existing in out_dir.glob("*.md"):
                if existing.resolve() not in written_files:
                    existing.unlink()
                    print(f"  Removed stale doc: {existing.name}")

        print(f"\nDone! Generated {len(written_files)} files in {out_dir} ({total_ids} total IDs).")
    else:
        out_path = args.output if args.output is not None else (repo_root / "other-info" / "unturned-ids.md")
        all_assets: list[dict] = []
        sources: list[str] = []

        print(f"Scanning Unturned installation at {args.unturned_dir}...")
        for _title, source_label, target_dir in targets:
            assets = scan_directory(target_dir, exclude_types)
            if assets:
                all_assets.extend(assets)
                sources.append(source_label)
                print(f"  {source_label:36s} | {len(assets):4d} IDs")

        source_summary = ", ".join(sources) if sources else "Bundles"
        write_markdown(
            out_path,
            "Unturned (Vanilla)",
            source_summary,
            all_assets,
            metadata_header=args.metadata_header,
        )
        print(f"\nDone! Generated {out_path} ({len(all_assets)} total IDs).")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
