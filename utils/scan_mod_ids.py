#!/usr/bin/env python3
"""Scan all Unturned mods in a Steam Workshop collection and generate Markdown ID docs.

On every run, this script:
1. Fetches all mod IDs in the Steam Workshop collection via the Steam Web API.
2. Bootstraps SteamCMD (if not already present) and downloads every mod in the collection.
3. Scans every mod's Unturned .dat / English.dat files for asset IDs, types, and names.
4. Writes one Markdown file per mod into the output directory (default: ../mod-ids).
5. Updates the mod IDs index file (default: ../crp-info/mod-ids-list.md).

Usage:
    python utils/scan_mod_ids.py
    python utils/scan_mod_ids.py --collection 3815472176
    python utils/scan_mod_ids.py --collection "https://steamcommunity.com/sharedfiles/filedetails/?id=3815472176" --no-clean
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

DEFAULT_COLLECTION_ID = "3815472176"
DEFAULT_APP_ID = 304930  # Unturned

STEAMCMD_WIN_URL = "https://steamcdn-a.akamaihd.net/client/installer/steamcmd.zip"
STEAMCMD_LINUX_URL = "https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz"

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
    "Vehicle", "Vehicle_Paint_Tool",
    "Gun", "Magazine", "Sight", "Barrel", "Grip", "Tactical", "Melee", "Throwable", "Charge", "Detonator",
    "Hat", "Mask", "Glasses", "Shirt", "Pants", "Vest", "Backpack",
    "Food", "Water", "Medical", "Farm", "Grower",
    "Barricade", "Storage", "Structure", "Tank", "Generator", "Sentry", "Trap", "Beacon", "Library", "Oil_Pump",
    "Supply", "Tool", "Fuel", "Refill", "Filter", "Tire", "Battery", "Optic", "Fisher", "Compass", "Map",
    "Cloud", "Arrest_Start", "Arrest_End",
    "Animal", "Small", "Medium", "Large", "Decal", "Resource", "NPC", "Dialogue", "Quest", "Vendor", "Effect", "Spawn",
]


def extract_collection_id(value: str) -> str:
    value = value.strip()
    if value.isdigit():
        return value
    parsed = urllib.parse.urlparse(value)
    qs = urllib.parse.parse_qs(parsed.query)
    if "id" in qs and qs["id"][0].isdigit():
        return qs["id"][0]
    m = re.search(r"\b(\d{6,})\b", value)
    if m:
        return m.group(1)
    raise ValueError(f"Could not extract a Steam Workshop collection ID from: {value}")


def steam_api_post(endpoint: str, payload: dict[str, str]) -> dict:
    encoded = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.steampowered.com/{endpoint}",
        data=encoded,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_collection_mods(collection_id: str) -> list[dict]:
    col_resp = steam_api_post(
        "ISteamRemoteStorage/GetCollectionDetails/v1/",
        {"collectioncount": "1", "publishedfileids[0]": collection_id},
    )
    col_details = col_resp["response"]["collectiondetails"][0]
    if col_details.get("result") != 1:
        raise RuntimeError(f"Steam API returned error for collection {collection_id}: {col_details}")

    children = col_details.get("children", [])
    mod_ids = [c["publishedfileid"] for c in children]
    if not mod_ids:
        raise RuntimeError(f"Collection {collection_id} contains no mods.")

    payload = {"itemcount": str(len(mod_ids))}
    for i, mid in enumerate(mod_ids):
        payload[f"publishedfileids[{i}]"] = mid

    details_resp = steam_api_post("ISteamRemoteStorage/GetPublishedFileDetails/v1/", payload)
    details_by_id = {
        d["publishedfileid"]: d
        for d in details_resp["response"]["publishedfiledetails"]
    }

    mods = []
    for mid in mod_ids:
        d = details_by_id.get(mid, {})
        mods.append({
            "id": mid,
            "title": d.get("title", mid).strip(),
            "app_id": int(d.get("consumer_app_id", DEFAULT_APP_ID)),
        })
    return mods


def ensure_steamcmd(steamcmd_dir: Path) -> Path:
    steamcmd_dir.mkdir(parents=True, exist_ok=True)
    is_win = platform.system().lower().startswith("win")
    exe = steamcmd_dir / ("steamcmd.exe" if is_win else "steamcmd.sh")
    if exe.is_file():
        return exe

    url = STEAMCMD_WIN_URL if is_win else STEAMCMD_LINUX_URL
    archive_path = steamcmd_dir / ("steamcmd.zip" if is_win else "steamcmd_linux.tar.gz")
    print(f"Downloading SteamCMD from {url}...")
    urllib.request.urlretrieve(url, archive_path)

    print(f"Extracting SteamCMD to {steamcmd_dir}...")
    if is_win:
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(steamcmd_dir)
    else:
        with tarfile.open(archive_path, "r:gz") as tf:
            tf.extractall(steamcmd_dir)
        exe.chmod(0o755)

    archive_path.unlink(missing_ok=True)
    if not exe.is_file():
        raise RuntimeError(f"SteamCMD executable not found after extraction: {exe}")
    return exe


def run_steamcmd_downloads(steamcmd_exe: Path, steamcmd_dir: Path, mods: list[dict]) -> None:
    script_path = steamcmd_dir / "download_collection.txt"
    lines = ["login anonymous"]
    for mod in mods:
        lines.append(f"workshop_download_item {mod['app_id']} {mod['id']} validate")
    lines.append("quit")
    script_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Downloading {len(mods)} mods via SteamCMD...")
    subprocess.run(
        [str(steamcmd_exe), "+runscript", str(script_path)],
        check=False,
    )


def download_all_mods(steamcmd_dir: Path, mods: list[dict]) -> dict[str, Path]:
    steamcmd_exe = ensure_steamcmd(steamcmd_dir)
    run_steamcmd_downloads(steamcmd_exe, steamcmd_dir, mods)

    # Verify all mods downloaded; retry any missing ones once
    missing = []
    mod_dirs: dict[str, Path] = {}
    for mod in mods:
        p = steamcmd_dir / "steamapps" / "workshop" / "content" / str(mod["app_id"]) / mod["id"]
        if p.is_dir() and any(p.iterdir()):
            mod_dirs[mod["id"]] = p
        else:
            missing.append(mod)

    if missing:
        print(f"Retrying {len(missing)} mod(s) that did not finish on the first pass...")
        run_steamcmd_downloads(steamcmd_exe, steamcmd_dir, missing)
        for mod in missing:
            p = steamcmd_dir / "steamapps" / "workshop" / "content" / str(mod["app_id"]) / mod["id"]
            if p.is_dir() and any(p.iterdir()):
                mod_dirs[mod["id"]] = p
            else:
                print(f"WARNING: Failed to download mod {mod['id']} ({mod['title']})", file=sys.stderr)

    return mod_dirs


def slugify_title(title: str, fallback: str) -> str:
    # Remove bracketed/parenthesized update tags like [3.28+], [Update 3], (Safes, Chests, Lockers)
    cleaned = re.sub(r"\[[^\]]*\]", " ", title)
    cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
    # Remove apostrophes so "Tyrant's" -> "tyrants"
    cleaned = cleaned.replace("'", "").replace("\u2019", "")
    # Replace non-alphanumeric runs with hyphens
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


def parse_asset_dat(filepath: Path) -> tuple[int | None, str | None]:
    try:
        with filepath.open("r", encoding="utf-8-sig", errors="replace") as f:
            raw_lines = f.readlines()
    except OSError:
        return None, None

    asset_id: int | None = None
    asset_type: str | None = None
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
        if in_valid_scope:
            m_id = re.match(r'^"?ID"?\s+"?(\d+)"?(?:\s*//.*)?$', line)
            if m_id and asset_id is None:
                asset_id = int(m_id.group(1))
            m_type = re.match(r'^"?Type"?\s+"?([^\s"]+)"?(?:\s*//.*)?$', line)
            if m_type and asset_type is None:
                asset_type = m_type.group(1)

        prev_token = line.strip('"')

    return asset_id, asset_type


def escape_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", "").replace("\n", " ").strip()


def heading_anchor(heading_text: str) -> str:
    slug = heading_text.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = slug.replace(" ", "-")
    return slug


def scan_mod(mod_dir: Path) -> list[dict]:
    assets: list[dict] = []
    for root_str, _dirs, files in os.walk(mod_dir):
        root = Path(root_str)
        rel_parts = {p.lower() for p in root.relative_to(mod_dir).parts}
        if rel_parts & {"editor", "environment", "terrain"}:
            continue

        dat_files = [
            fn for fn in files
            if fn.lower().endswith(".dat")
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
            name = eng_name if eng_name else Path(fn).stem.replace("_", " ")
            assets.append({
                "id": asset_id,
                "type": asset_type or "Unknown",
                "name": name,
            })

    return assets


def write_mod_markdown(out_path: Path, mod: dict, assets: list[dict]) -> None:
    by_type: dict[str, list[dict]] = defaultdict(list)
    for asset in assets:
        by_type[asset["type"]].append(asset)

    for t in by_type:
        by_type[t].sort(key=lambda x: (x["id"], x["name"].lower()))

    lines = [
        f"# {mod['title']}",
        "",
        f"- **Workshop ID:** `{mod['id']}`",
        f"- **Workshop Link:** <https://steamcommunity.com/sharedfiles/filedetails/?id={mod['id']}>",
        f"- **Total IDs:** {len(assets)}",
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

    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")


def write_mod_list_markdown(index_path: Path, collection_id: str, mods: list[dict]) -> None:
    lines = [
        "# Cable Creative Roleplay | Mod IDs",
        "",
        "*If you have any suggestions for this document, please let us know on Discord!*",
        "",
        f"Browse item, vehicle, and object IDs for every mod in our [Steam Workshop Collection](https://steamcommunity.com/sharedfiles/filedetails/?id={collection_id}).",
        "",
        "| Mod | ID List |",
        "| --- | --- |",
    ]

    for mod in sorted(mods, key=lambda m: (not m["title"][:1].isalnum(), m["title"].lower())):
        lines.append(f"| {escape_md(mod['title'])} | [View IDs](/mod-ids/{mod['id']}) |")

    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    default_out = repo_root / "mod-ids"
    default_index = repo_root / "crp-info" / "mod-ids-list.md"
    default_steamcmd = Path(tempfile.gettempdir()) / "cablenetwork-steamcmd"

    parser = argparse.ArgumentParser(
        description="Download all Unturned mods in a Steam Workshop collection and generate Markdown ID docs."
    )
    parser.add_argument(
        "--collection",
        default=DEFAULT_COLLECTION_ID,
        help=f"Steam Workshop collection ID or URL (default: {DEFAULT_COLLECTION_ID})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=default_out,
        help=f"Output directory for Markdown files (default: {default_out})",
    )
    parser.add_argument(
        "--steamcmd-dir",
        type=Path,
        default=default_steamcmd,
        help=f"Directory for SteamCMD and downloaded Workshop content (default: {default_steamcmd})",
    )
    parser.add_argument(
        "--clean",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Remove .md files in the output directory that are not in the collection (default: True; use --no-clean to keep stale files)",
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=default_index,
        help=f"Mod IDs index Markdown file to update (default: {default_index})",
    )
    parser.add_argument(
        "--update-index",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Update the mod IDs index file with the current collection (default: True; use --no-update-index to skip)",
    )
    args = parser.parse_args()

    collection_id = extract_collection_id(args.collection)
    print(f"Fetching collection {collection_id} from Steam API...")
    mods = fetch_collection_mods(collection_id)
    print(f"Found {len(mods)} mods in collection {collection_id}.")

    mod_dirs = download_all_mods(args.steamcmd_dir, mods)

    args.output.mkdir(parents=True, exist_ok=True)
    used_slugs: set[str] = set()
    expected_files: set[Path] = set()
    written_files: set[Path] = set()
    total_ids = 0

    for mod in mods:
        slug = slugify_title(mod["title"], mod["id"])
        if slug in used_slugs:
            slug = f"{slug}-{mod['id']}"
        used_slugs.add(slug)

        out_path = args.output / f"{slug}.md"
        expected_files.add(out_path.resolve())

        mod_dir = mod_dirs.get(mod["id"])
        if not mod_dir:
            continue

        assets = scan_mod(mod_dir)
        write_mod_markdown(out_path, mod, assets)
        written_files.add(out_path.resolve())
        total_ids += len(assets)
        print(f"  {out_path.name:36s} | {len(assets):4d} IDs | {mod['title']}")

    if args.clean:
        for existing in args.output.glob("*.md"):
            if existing.resolve() not in expected_files:
                existing.unlink()
                print(f"  Removed stale doc: {existing.name}")

    if args.update_index:
        write_mod_list_markdown(args.index, collection_id, mods)
        print(f"Updated mod list index: {args.index}")

    print(f"\nDone! Generated {len(written_files)} files in {args.output} ({total_ids} total IDs).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
