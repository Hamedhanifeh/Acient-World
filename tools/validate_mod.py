#!/usr/bin/env python3
"""Cross-platform static validator for Ancient World Lite."""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod" / "Ancient_World_Lite"
OUTER_DESCRIPTOR = ROOT / "mod" / "Ancient_World_Lite.mod"
COMPATIBILITY = ROOT / "references" / "compatibility.json"


def structural_balance(text: str) -> tuple[int, int, bool]:
    braces_open = 0
    braces_close = 0
    in_string = False
    escaped = False
    for raw_line in text.splitlines():
        line = raw_line
        if not in_string and "#" in line:
            line = line.split("#", 1)[0]
        for char in line:
            if escaped:
                escaped = False
                continue
            if char == "\\" and in_string:
                escaped = True
                continue
            if char == '"':
                in_string = not in_string
            elif not in_string and char == "{":
                braces_open += 1
            elif not in_string and char == "}":
                braces_close += 1
    return braces_open, braces_close, in_string


def descriptor_value(text: str, key: str) -> str | None:
    match = re.search(rf'(?m)^{re.escape(key)}="([^"]+)"', text)
    return match.group(1) if match else None


def bmp_province_adjacency(
    path: Path,
    colour_to_province: dict[tuple[int, int, int], int],
) -> tuple[dict[int, set[int]], set[tuple[int, int, int]]]:
    """Read an uncompressed 24-bit province BMP using only the standard library."""
    raw = path.read_bytes()
    if raw[:2] != b"BM" or len(raw) < 54:
        raise ValueError("invalid BMP header")
    pixel_offset = struct.unpack_from("<I", raw, 10)[0]
    width = struct.unpack_from("<i", raw, 18)[0]
    signed_height = struct.unpack_from("<i", raw, 22)[0]
    bits_per_pixel = struct.unpack_from("<H", raw, 28)[0]
    compression = struct.unpack_from("<I", raw, 30)[0]
    if width <= 0 or signed_height == 0 or bits_per_pixel != 24 or compression != 0:
        raise ValueError("provinces.bmp must be an uncompressed 24-bit BMP")
    height = abs(signed_height)
    row_stride = ((width * 3 + 3) // 4) * 4
    rows: list[list[int]] = []
    unknown_colours: set[tuple[int, int, int]] = set()
    for file_y in range(height):
        start = pixel_offset + file_y * row_stride
        row: list[int] = []
        for x in range(width):
            blue, green, red = raw[start + x * 3 : start + x * 3 + 3]
            colour = (red, green, blue)
            province_id = colour_to_province.get(colour, 0)
            if not province_id:
                unknown_colours.add(colour)
            row.append(province_id)
        rows.append(row)

    adjacency: dict[int, set[int]] = {province_id: set() for province_id in colour_to_province.values()}
    for y, row in enumerate(rows):
        next_row = rows[y + 1] if y + 1 < height else None
        for x, province_id in enumerate(row):
            neighbours = [row[(x + 1) % width]]
            if next_row is not None:
                neighbours.append(next_row[x])
            for neighbour_id in neighbours:
                if province_id and neighbour_id and province_id != neighbour_id:
                    adjacency[province_id].add(neighbour_id)
                    adjacency[neighbour_id].add(province_id)
    return adjacency, unknown_colours


def direct_block_keys(text: str) -> list[str]:
    """Return assignments that open blocks directly inside the file's root block."""
    depth = 0
    keys: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0]
        if depth == 1:
            match = re.match(r"\s*([A-Za-z0-9_]+)\s*=\s*\{", line)
            if match:
                keys.append(match.group(1))
        depth += line.count("{") - line.count("}")
    return keys


def dds_dimensions(path: Path) -> tuple[int, int, int] | None:
    """Return width, height and pixel depth from a classic DDS header."""
    raw = path.read_bytes()
    if raw[:4] != b"DDS " or len(raw) < 128:
        return None
    return (
        struct.unpack_from("<I", raw, 16)[0],
        struct.unpack_from("<I", raw, 12)[0],
        struct.unpack_from("<I", raw, 88)[0],
    )


def main() -> int:
    issues: list[str] = []

    if not MOD.is_dir():
        print(f"FAIL: missing canonical source directory: {MOD}")
        return 1
    if not OUTER_DESCRIPTOR.is_file():
        print(f"FAIL: missing launcher descriptor: {OUTER_DESCRIPTOR}")
        return 1

    compatibility = json.loads(COMPATIBILITY.read_text(encoding="utf-8"))
    descriptor = (MOD / "descriptor.mod").read_text(encoding="utf-8-sig")
    outer = OUTER_DESCRIPTOR.read_text(encoding="utf-8-sig")
    version = descriptor_value(descriptor, "version")
    outer_version = descriptor_value(outer, "version")
    supported = descriptor_value(descriptor, "supported_version")
    outer_supported = descriptor_value(outer, "supported_version")

    if version != outer_version:
        issues.append(f"descriptor version mismatch: {version!r} != {outer_version!r}")
    if version != compatibility["mod_version"]:
        issues.append("descriptor version does not match compatibility.json")
    if supported != compatibility["supported_version"] or supported != outer_supported:
        issues.append("supported_version mismatch")
    if 'path="mod/Ancient_World_Lite"' not in outer:
        issues.append("outer descriptor has an unexpected launcher path")

    required_replace_paths = {
        "common/ai_areas",
        "common/ai_faction_theaters",
        "common/ai_strategy",
        "common/ai_strategy_plans",
        "common/bookmarks",
        "common/decisions",
        "common/national_focus",
        "common/on_actions",
        "common/scripted_triggers",
        "events",
        "history/countries",
        "history/diplomacy",
        "history/states",
        "history/units",
        "map",
        "map/strategicregions",
        "tutorial",
        "tests",
    }
    unsafe_replace_paths = {
        "common/country_tags",
        "common/technologies",
    }
    for label, contents in (("inner", descriptor), ("outer", outer)):
        replace_paths = set(re.findall(r'(?m)^replace_path="([^"]+)"', contents))
        for path in sorted(required_replace_paths - replace_paths):
            issues.append(f"{label} descriptor lacks required replace_path: {path}")
        for path in sorted(unsafe_replace_paths & replace_paths):
            issues.append(f"{label} descriptor uses unsafe replace_path: {path}")


    text_suffixes = {".txt", ".gfx", ".mod", ".yml"}
    for path in list(MOD.rglob("*")) + [OUTER_DESCRIPTOR]:
        if path.is_file() and path.suffix.lower() in text_suffixes:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            opened, closed, in_string = structural_balance(text)
            if opened != closed:
                issues.append(f"brace mismatch in {path.relative_to(ROOT)}: {opened}/{closed}")
            if in_string:
                issues.append(f"unterminated quoted string in {path.relative_to(ROOT)}")

    localisation_files = sorted((MOD / "localisation").rglob("*.yml"))
    localisation_keys: dict[str, Path] = {}
    for path in localisation_files:
        raw = path.read_bytes()
        if not raw.startswith(b"\xef\xbb\xbf"):
            issues.append(f"localisation file lacks UTF-8 BOM: {path.relative_to(ROOT)}")
        text = raw.decode("utf-8-sig")
        for key in re.findall(r"(?m)^\s*([A-Za-z0-9_.-]+):", text):
            if key == "l_english":
                continue
            if key in localisation_keys:
                issues.append(f"duplicate localisation key: {key}")
            localisation_keys[key] = path

    focus_path = MOD / "common" / "national_focus" / "awl_focus_trees.txt"
    focus_text = focus_path.read_text(encoding="utf-8-sig")
    all_focus_file_ids = re.findall(
        r"(?m)^\s*id\s*=\s*(awl_[a-z0-9_]+)\s*$", focus_text
    )
    focus_tree_ids = set(
        re.findall(
            r"(?ms)^focus_tree\s*=\s*\{\s*id\s*=\s*(awl_[a-z0-9_]+)\s*$",
            focus_text,
        )
    )
    focus_ids = [focus_id for focus_id in all_focus_file_ids if focus_id not in focus_tree_ids]
    expected_focuses = compatibility["expected_focus_count"]
    if len(focus_ids) != expected_focuses or len(set(focus_ids)) != expected_focuses:
        issues.append(f"expected {expected_focuses} unique focuses, found {len(set(focus_ids))}")
    for focus_id in focus_ids:
        if focus_id not in localisation_keys or f"{focus_id}_desc" not in localisation_keys:
            issues.append(f"missing focus localisation: {focus_id}")
    for reference in re.findall(
        r"focus\s*=\s*(awl_[a-z0-9_]+)", focus_text
    ):
        if reference not in focus_ids:
            issues.append(f"focus prerequisite refers to missing id: {reference}")

    idea_text = (MOD / "common" / "ideas" / "awl_ideas.txt").read_text(
        encoding="utf-8-sig"
    )
    idea_ids = set(re.findall(r"(?m)^\s{2,}(awl_[a-z0-9_]+)\s*=\s*\{", idea_text))
    all_script_text = "\n".join(
        path.read_text(encoding="utf-8-sig", errors="replace")
        for path in MOD.rglob("*.txt")
    )
    for idea_ref in re.findall(r"add_ideas\s*=\s*(awl_[a-z0-9_]+)", all_script_text):
        if idea_ref not in idea_ids:
            issues.append(f"script refers to undefined idea: {idea_ref}")
    for idea_id in idea_ids:
        if idea_id not in localisation_keys or f"{idea_id}_desc" not in localisation_keys:
            issues.append(f"missing idea localisation: {idea_id}")

    event_text = (MOD / "events" / "awl_events.txt").read_text(encoding="utf-8-sig")
    event_ids = re.findall(r"(?m)^\s*id\s*=\s*(awl\.\d+)\s*$", event_text)
    if len(event_ids) != len(set(event_ids)):
        issues.append("duplicate event id")
    for event_id in event_ids:
        for suffix in (".t", ".desc"):
            if f"{event_id}{suffix}" not in localisation_keys:
                issues.append(f"missing event localisation: {event_id}{suffix}")

    equipment_dir = MOD / "common" / "units" / "equipment"
    equipment_files = sorted(equipment_dir.glob("*.txt"))
    equipment_objects: list[str] = []
    for path in equipment_files:
        text = path.read_text(encoding="utf-8-sig")
        equipment_objects.extend(direct_block_keys(text))
        for value in re.findall(r"fuel_consumption\s*=\s*([0-9.]+)", text):
            if float(value) != 0:
                issues.append(f"non-zero ancient equipment fuel use in {path.name}: {value}")
    expected_equipment = compatibility["expected_equipment_object_count"]
    if len(equipment_objects) != expected_equipment:
        issues.append(f"expected {expected_equipment} equipment objects, found {len(equipment_objects)}")
    for equipment_id in equipment_objects:
        if equipment_id not in localisation_keys:
            issues.append(f"missing equipment localisation: {equipment_id}")

    ancient_equipment_expectations = {
        "anti_air.txt": (r"air_attack\s*=\s*0(?:\.0+)?\b", "missile troops must not retain modern air attack"),
        "mechanized.txt": (r"hardness\s*=\s*0\.0[568]\b", "war chariots must retain low ancient hardness"),
        "awl_oared_warships.txt": (r"alias\s*=\s*destroyer\b", "oared ships need the screen-ship definition alias"),
    }
    for filename, (pattern, message) in ancient_equipment_expectations.items():
        path = equipment_dir / filename
        if not path.is_file() or not re.search(pattern, path.read_text(encoding="utf-8-sig")):
            issues.append(message)

    naval_oob_files = sorted((MOD / "history" / "units").glob("*_274_naval.txt"))
    if len(naval_oob_files) != compatibility["expected_naval_oob_count"]:
        issues.append(
            f"expected {compatibility['expected_naval_oob_count']} naval OOB files, "
            f"found {len(naval_oob_files)}"
        )
    naval_oob_names = {path.stem for path in naval_oob_files}
    country_history_text = "\n".join(
        path.read_text(encoding="utf-8-sig")
        for path in sorted((MOD / "history" / "countries").glob("*.txt"))
    )
    referenced_naval_oobs = set(re.findall(r'set_naval_oob\s*=\s*"([^"]+)"', country_history_text))
    for missing_oob in sorted(referenced_naval_oobs - naval_oob_names):
        issues.append(f"country history refers to missing naval OOB: {missing_oob}")
    for path in naval_oob_files:
        text = path.read_text(encoding="utf-8-sig")
        if "awl_" not in text or "definition = destroyer" not in text:
            issues.append(f"naval OOB does not use ancient oared warships: {path.name}")

    oared_icon = MOD / "gfx" / "interface" / "equipment" / "awl_oared_warship.dds"
    if not oared_icon.is_file() or dds_dimensions(oared_icon) != (120, 60, 32):
        issues.append("ancient oared-warship icon must be a 120x60 32-bit DDS")

    required_ui_overrides = {
        "DEPLOYMENT_DEPLOYMENT_LABEL",
        "DEPLOYMENT_DESIGNER",
        "DEPLOYMENT_TEMPLATE_LABEL",
        "REINFORCEMENT",
        "UPGRADES",
        "SUPPLY_TRUCKS",
        "OPERATIONS",
        "RAIDS",
        "GARRISONS",
        "DESIGNER_BASE_STATS_LABEL",
        "DESIGNER_COMBAT_STATS_LABEL",
        "DESIGNER_EQUIPMENT_STATS_LABEL",
        "STAT_COMMON_MAX_ORG",
        "STAT_ARMY_HARDNESS",
        "STAT_ARMY_SOFT_ATTACK",
        "STAT_ARMY_HARD_ATTACK",
        "STAT_AIR_ATTACK",
        "STAT_ARMY_FUEL_CAPACITY",
        "STAT_COMMON_FUEL_CONSUMPTION",
        "infantry_folder",
        "armour_folder",
        "air_techs_folder",
        "secret_weapons_folder",
        "PRODUCTION_MATERIALS_STEEL",
        "PRODUCTION_PRODUCTION_LABEL",
        "LOGISTICS_LOGISTICS_LABEL",
        "supply_node",
        "rail_way",
        "TRAINS",
    }
    for key in sorted(required_ui_overrides - localisation_keys.keys()):
        issues.append(f"missing ancient UI terminology override: {key}")

    model_dir = MOD / "gfx" / "models" / "units" / "ancient"
    required_model_files = {
        "awl_spear.mesh",
        "awl_round_shield.mesh",
        "awl_spear_diffuse.dds",
        "awl_round_shield_diffuse.dds",
        "awl_achaemenid_infantry_diffuse.dds",
        "awl_hellenic_infantry_diffuse.dds",
        "awl_western_infantry_diffuse.dds",
        "awl_tribal_infantry_diffuse.dds",
    }
    for filename in sorted(required_model_files):
        path = model_dir / filename
        if not path.is_file():
            issues.append(f"missing ancient unit model asset: {filename}")
        elif path.suffix == ".mesh" and path.read_bytes()[:4] != b"@@b@":
            issues.append(f"invalid Clausewitz mesh header: {filename}")
        elif path.suffix == ".dds" and path.read_bytes()[:4] != b"DDS ":
            issues.append(f"invalid unit texture header: {filename}")

    model_gfx = MOD / "gfx" / "entities" / "awl_ancient_units.gfx"
    model_asset = MOD / "gfx" / "entities" / "awl_ancient_units.asset"
    if not model_gfx.is_file() or not model_asset.is_file():
        issues.append("missing ancient unit entity definitions")
    else:
        gfx_text = model_gfx.read_text(encoding="utf-8-sig")
        asset_text = model_asset.read_text(encoding="utf-8-sig")
        for culture in ("achaemenid", "hellenic", "western", "tribal"):
            if f'awl_{culture}_infantry_mesh' not in gfx_text:
                issues.append(f"missing cultural unit mesh definition: {culture}")
        for tag in ("AEM", "ARB", "ATH", "CEL", "ETR", "IBE", "ION", "KMT", "KPR",
                    "LAC", "LBY", "MCD", "PHO", "PUN", "RME", "SCY", "SRA", "TBE", "THR"):
            for entity_name in (f"{tag}_infantry_entity", f"{tag}_cavalry_entity"):
                if f'name = "{entity_name}"' not in asset_text:
                    issues.append(f"missing country ancient model assignment: {entity_name}")
        if "weapon_rifle" in asset_text or "weapon_mg" in asset_text:
            issues.append("ancient unit entity file still attaches a modern firearm")

    for path in equipment_files:
        text = path.read_text(encoding="utf-8-sig")
        for value in re.findall(r"(?m)^\s*year\s*=\s*(\d+)\s*$", text):
            year = int(value)
            if not 250 <= year <= 300:
                issues.append(f"equipment year outside ancient campaign range in {path.name}: {year}")

    tutorial_path = MOD / "tutorial" / "tutorial.txt"
    if not tutorial_path.is_file():
        issues.append("missing safe total-conversion tutorial override")
    else:
        tutorial_text = tutorial_path.read_text(encoding="utf-8-sig")
        if not re.search(r"(?m)^\s*tutorial\s*=\s*\{", tutorial_text):
            issues.append("tutorial override must contain at least one tutorial entry")
        if re.search(r"(?m)^\s*(?:state|target|direction_pointer)\s*=\s*\d+", tutorial_text):
            issues.append("tutorial override contains a hard-coded map reference")
        if re.search(r"(?m)^\s*highlight_(?:states|provinces)(?:_trigger)?\s*=", tutorial_text):
            issues.append("tutorial override contains a hard-coded highlighted map reference")

    map_dir = MOD / "map"
    required_map_files = {
        "buildings.txt", "colors.txt", "default.map", "definition.csv", "provinces.bmp", "terrain.bmp",
        "rivers.bmp", "heightmap.bmp", "world_normal.bmp", "continent.txt",
        "adjacencies.csv", "supply_nodes.txt", "trees.bmp", "unitstacks.txt",
    }
    for filename in sorted(required_map_files):
        if not (map_dir / filename).is_file():
            issues.append(f"missing custom map file: {filename}")

    expected_dimensions = compatibility["expected_map_dimensions"]
    for filename in ("provinces.bmp", "terrain.bmp", "rivers.bmp", "heightmap.bmp"):
        path = map_dir / filename
        if not path.is_file():
            continue
        raw = path.read_bytes()
        if raw[:2] != b"BM" or len(raw) < 26:
            issues.append(f"invalid BMP map file: {filename}")
            continue
        width = struct.unpack_from("<i", raw, 18)[0]
        height = abs(struct.unpack_from("<i", raw, 22)[0])
        if (width, height) != (expected_dimensions["width"], expected_dimensions["height"]):
            issues.append(f"map dimension mismatch for {filename}: {(width, height)}")

    definition = map_dir / "definition.csv"
    province_ids: set[int] = set()
    colour_to_province: dict[tuple[int, int, int], int] = {}
    if definition.is_file():
        definition_rows = [
            line.split(";")
            for line in definition.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        ]
        province_rows = [row for row in definition_rows if row[0].isdigit() and int(row[0]) > 0]
        province_count = len(province_rows)
        if province_count != compatibility["expected_province_count"]:
            issues.append(f"expected {compatibility['expected_province_count']} provinces, found {province_count}")
        province_ids = {int(row[0]) for row in province_rows}
        colour_to_province = {
            (int(row[1]), int(row[2]), int(row[3])): int(row[0])
            for row in province_rows
        }
        if province_ids != set(range(1, province_count + 1)):
            issues.append("province ids are not contiguous from 1")
        coastal_ids = {int(row[0]) for row in province_rows if row[5] == "true"}
        building_lines = (map_dir / "buildings.txt").read_text(encoding="utf-8-sig").splitlines()
        if (map_dir / "buildings.txt").read_bytes().endswith((b"\n", b"\r")):
            issues.append("buildings.txt must not end with a blank parser row")
        port_rows = [line.split(";") for line in building_lines if ";naval_base_spawn;" in line]
        port_ids = {int(row[6]) for row in port_rows if len(row) == 7}
        if port_ids != coastal_ids:
            issues.append("coastal provinces do not exactly match naval-base spawn positions")
        for row in port_rows:
            if len(row) != 7 or not 1 <= int(row[0]) <= compatibility["expected_state_count"]:
                issues.append(f"invalid naval-base spawn row: {';'.join(row)}")
        required_state_sites = {
            "air_base": 1,
            "rocket_site_spawn": 1,
            "anti_air_building": 3,
        }
        parsed_building_rows = [line.split(";") for line in building_lines if line.strip()]
        for state_id in range(1, compatibility["expected_state_count"] + 1):
            for building_type, expected_count in required_state_sites.items():
                actual_count = sum(
                    len(row) == 7
                    and row[0] == str(state_id)
                    and row[1] == building_type
                    for row in parsed_building_rows
                )
                if actual_count != expected_count:
                    issues.append(
                        f"state {state_id} needs {expected_count} {building_type} sites, "
                        f"found {actual_count}"
                    )

    strategic_ids: set[int] = set()
    province_strategic_regions: dict[int, list[int]] = {}
    for path in sorted((map_dir / "strategicregions").glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig")
        match = re.search(r"(?m)^\s*id\s*=\s*(\d+)\s*$", text)
        if not match:
            issues.append(f"missing strategic-region id: {path.name}")
            continue
        region_id = int(match.group(1))
        strategic_ids.add(region_id)
        provinces_match = re.search(r"\bprovinces\s*=\s*\{([^}]*)\}", text, re.DOTALL)
        if not provinces_match:
            issues.append(f"missing strategic-region provinces: {path.name}")
            continue
        for token in re.findall(r"\d+", provinces_match.group(1)):
            province_strategic_regions.setdefault(int(token), []).append(region_id)
    if strategic_ids != set(range(1, len(strategic_ids) + 1)):
        issues.append("strategic-region ids are not contiguous from 1")
    if definition.is_file():
        missing_regions = province_ids - province_strategic_regions.keys()
        duplicate_regions = {
            province_id: regions
            for province_id, regions in province_strategic_regions.items()
            if len(regions) != 1
        }
        if missing_regions:
            issues.append(f"{len(missing_regions)} provinces are missing from strategic regions")
        if duplicate_regions:
            issues.append(f"{len(duplicate_regions)} provinces appear in multiple strategic regions")
        provinces_bmp = map_dir / "provinces.bmp"
        if provinces_bmp.is_file() and colour_to_province:
            try:
                adjacency, unknown_colours = bmp_province_adjacency(
                    provinces_bmp,
                    colour_to_province,
                )
            except (ValueError, struct.error) as exc:
                issues.append(f"cannot validate province connectivity: {exc}")
            else:
                if unknown_colours:
                    issues.append(
                        f"provinces.bmp contains {len(unknown_colours)} undefined colours"
                    )
                for region_id in sorted(strategic_ids):
                    members = {
                        province_id
                        for province_id, regions in province_strategic_regions.items()
                        if region_id in regions
                    }
                    if not members:
                        issues.append(f"strategic region {region_id} has no provinces")
                        continue
                    reached: set[int] = set()
                    pending = [next(iter(members))]
                    while pending:
                        province_id = pending.pop()
                        if province_id in reached:
                            continue
                        reached.add(province_id)
                        pending.extend((adjacency[province_id] & members) - reached)
                    if reached != members:
                        issues.append(
                            f"strategic region {region_id} is disconnected "
                            f"({len(members) - len(reached)} separated provinces)"
                        )

    state_paths = list((MOD / "history" / "states").glob("*.txt"))
    state_count = len(state_paths)
    if state_count != compatibility["expected_state_count"]:
        issues.append(f"expected {compatibility['expected_state_count']} states, found {state_count}")
    for path in state_paths:
        text = path.read_text(encoding="utf-8-sig")
        state_id_match = re.search(r"(?m)^\s*id\s*=\s*(\d+)\s*$", text)
        provinces_match = re.search(r"\bprovinces\s*=\s*\{([^}]*)\}", text, re.DOTALL)
        if not state_id_match or not provinces_match:
            continue
        regions = {
            region_id
            for province_id in map(int, re.findall(r"\d+", provinces_match.group(1)))
            for region_id in province_strategic_regions.get(province_id, [])
        }
        if len(regions) != 1:
            issues.append(
                f"state {state_id_match.group(1)} spans {len(regions)} strategic regions"
            )

    tags_path = MOD / "common" / "country_tags" / "00_awl_countries.txt"
    country_count = 0
    country_tags: list[str] = []
    if tags_path.is_file():
        country_tags = re.findall(
            r"(?m)^([A-Z0-9]{3})\s*=",
            tags_path.read_text(encoding="utf-8-sig"),
        )
        country_count = len(country_tags)
    if country_count != compatibility["expected_country_count"]:
        issues.append(f"expected {compatibility['expected_country_count']} countries, found {country_count}")
    names_path = MOD / "common" / "names" / "00_awl_names.txt"
    names_text = names_path.read_text(encoding="utf-8-sig") if names_path.is_file() else ""
    for tag in country_tags:
        if not re.search(rf"(?m)^{tag}\s*=\s*\{{", names_text):
            issues.append(f"missing character name pool for {tag}")

    defines_path = MOD / "common" / "defines" / "awl_defines.lua"
    defines_text = defines_path.read_text(encoding="utf-8-sig") if defines_path.is_file() else ""
    if compatibility["internal_start_date"] not in defines_text:
        issues.append("ancient campaign start date is missing from defines")

    custom_gfx = MOD / "interface" / "awl_graphics.gfx"
    custom_gfx_text = custom_gfx.read_text(encoding="utf-8-sig") if custom_gfx.is_file() else ""
    for sprite in ("GFX_awl_focus_weapons", "GFX_awl_focus_siege", "GFX_awl_focus_road", "GFX_awl_focus_fleet", "GFX_awl_focus_authority"):
        if sprite not in custom_gfx_text:
            issues.append(f"missing custom focus sprite: {sprite}")

    icon_gfx = MOD / "interface" / "awl_icon_pack.gfx"
    icon_gfx_text = icon_gfx.read_text(encoding="utf-8-sig") if icon_gfx.is_file() else ""
    for focus_id in focus_ids:
        icon_path = MOD / "gfx" / "interface" / "goals" / f"{focus_id}.dds"
        if not icon_path.is_file():
            issues.append(f"missing dedicated focus icon: {focus_id}")
        elif dds_dimensions(icon_path) != (100, 88, 32):
            issues.append(f"invalid focus icon format: {focus_id}")
        if f'GFX_{focus_id}"' not in icon_gfx_text:
            issues.append(f"missing focus sprite registration: {focus_id}")
        if f'GFX_{focus_id}_shine"' not in icon_gfx_text:
            issues.append(f"missing focus shine registration: {focus_id}")

    expected_icon_sets = {
        "technologies": (compatibility["expected_technology_icon_count"], (64, 64, 32)),
        "ideas": (compatibility["expected_idea_icon_count"], (60, 68, 32)),
        "decisions": (compatibility["expected_decision_icon_count"], (33, 32, 32)),
    }
    for directory, (expected_count, wanted) in expected_icon_sets.items():
        paths = sorted((MOD / "gfx" / "interface" / directory).glob("*.dds"))
        if len(paths) != expected_count:
            issues.append(f"expected {expected_count} {directory} icons, found {len(paths)}")
        for path in paths:
            if dds_dimensions(path) != wanted:
                issues.append(f"invalid {directory} icon format: {path.name}")

    expected_template_ids = set(range(44)) | set(range(65, 122))
    for directory, wanted in (
        ("division_templates_large", (76, 42, 32)),
        ("division_templates_small", (30, 12, 32)),
    ):
        paths = sorted((MOD / "gfx" / "interface" / "counters" / directory).glob("custom_template_*.dds"))
        actual_ids = {int(path.stem.rsplit("_", 1)[1]) for path in paths}
        if actual_ids != expected_template_ids:
            issues.append(f"incomplete ancient division symbol set: {directory}")
        for path in paths:
            if dds_dimensions(path) != wanted:
                issues.append(f"invalid division symbol format: {path.name}")

    unit_motifs = {"infantry", "cavalry", "motorized", "mechanized", "art", "anti_air", "at", "marine", "engineer"}
    for motif in unit_motifs:
        large = MOD / "gfx" / "interface" / "counters" / "divisions_large" / f"unit_{motif}_icon.dds"
        small = MOD / "gfx" / "interface" / "counters" / "divisions_small" / f"onmap_unit_{motif}_icon.dds"
        for path, wanted in ((large, (152, 42, 32)), (small, (60, 12, 32))):
            if not path.is_file() or dds_dimensions(path) != wanted:
                issues.append(f"missing or invalid ancient unit icon: {path.relative_to(MOD)}")

    for gfx_path in (custom_gfx, icon_gfx):
        if not gfx_path.is_file():
            continue
        gfx_text = gfx_path.read_text(encoding="utf-8-sig")
        for texture in re.findall(r'(?:texturefile|animationmaskfile)\s*=\s*"([^"]+)"', gfx_text, re.IGNORECASE):
            if texture.startswith("gfx/interface/goals/shine_overlay"):
                continue
            if not (MOD / texture).is_file():
                issues.append(f"missing registered texture in {gfx_path.name}: {texture}")

    for filename, expected in compatibility["expected_portraits"].items():
        path = MOD / "gfx" / "leaders" / "AWL" / filename
        if not path.is_file():
            issues.append(f"missing portrait: {filename}")
            continue
        actual = dds_dimensions(path)
        if actual is None:
            issues.append(f"invalid DDS portrait: {filename}")
            continue
        wanted = (expected["width"], expected["height"], expected["bits_per_pixel"])
        if actual != wanted:
            issues.append(f"portrait format mismatch for {filename}: {actual} != {wanted}")

    for flag_dir in (MOD / "gfx" / "flags", MOD / "gfx" / "flags" / "medium", MOD / "gfx" / "flags" / "small"):
        for tag in country_tags:
            flag_path = flag_dir / f"{tag}.tga"
            if not flag_path.is_file():
                issues.append(f"missing flag texture: {flag_path.relative_to(MOD)}")
                continue
            raw = flag_path.read_bytes()
            if len(raw) < 18 or raw[16] != 32:
                issues.append(f"flag texture is not 32-bit: {flag_path.relative_to(MOD)}")

    on_actions = (MOD / "common" / "on_actions" / "awl_on_actions.txt").read_text(
        encoding="utf-8-sig"
    )
    for recurring in ("on_daily", "on_weekly", "on_monthly"):
        if re.search(rf"(?m)^\s*{recurring}\s*=", on_actions):
            issues.append(f"performance rule violated: {recurring} is present")

    if issues:
        print("ANCIENT_WORLD_LITE_VALIDATION=FAIL")
        for issue in issues:
            print(f"- {issue}")
        return 1

    size_bytes = sum(path.stat().st_size for path in MOD.rglob("*") if path.is_file())
    print("ANCIENT_WORLD_LITE_VALIDATION=PASS")
    print(f"version={version}")
    print(f"files={sum(1 for path in MOD.rglob('*') if path.is_file())}")
    print(f"focuses={len(focus_ids)}")
    print(f"equipment_objects={len(equipment_objects)}")
    print(f"mod_size_kib={size_bytes / 1024:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
