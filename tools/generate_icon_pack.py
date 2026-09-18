#!/usr/bin/env python3
"""Generate the lightweight Ancient World Lite UI icon pack.

The artwork is intentionally vector-like and rendered locally at 4x resolution.
That gives HOI4 crisp DDS assets without adding runtime scripts or large textures.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod" / "Ancient_World_Lite"
SCALE = 4

GOLD = (218, 174, 82, 255)
LIGHT_GOLD = (247, 218, 135, 255)
BRONZE = (119, 73, 37, 255)
DARK = (31, 24, 22, 255)
CRIMSON = (116, 27, 30, 255)
BLUE = (36, 68, 82, 255)
GREEN = (58, 92, 65, 255)
IVORY = (223, 215, 181, 255)


def save_dds(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGBA").save(path, format="DDS")


def canvas(size: tuple[int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", (size[0] * SCALE, size[1] * SCALE), (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def downsample(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    return image.resize(size, Image.Resampling.LANCZOS)


def box_scaled(box: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    return tuple(round(value * SCALE) for value in box)  # type: ignore[return-value]


def line(draw: ImageDraw.ImageDraw, points, fill=GOLD, width=3) -> None:
    draw.line([(round(x * SCALE), round(y * SCALE)) for x, y in points], fill=fill, width=max(1, width * SCALE), joint="curve")


def polygon(draw: ImageDraw.ImageDraw, points, fill=GOLD, outline=None, width=1) -> None:
    pts = [(round(x * SCALE), round(y * SCALE)) for x, y in points]
    draw.polygon(pts, fill=fill)
    if outline:
        draw.line(pts + [pts[0]], fill=outline, width=max(1, width * SCALE), joint="curve")


def ellipse(draw: ImageDraw.ImageDraw, box, fill=GOLD, outline=None, width=1) -> None:
    draw.ellipse(box_scaled(box), fill=fill, outline=outline, width=max(1, width * SCALE))


def rectangle(draw: ImageDraw.ImageDraw, box, fill=GOLD, outline=None, width=1, radius=0) -> None:
    scaled = box_scaled(box)
    if radius:
        draw.rounded_rectangle(scaled, radius=radius * SCALE, fill=fill, outline=outline, width=max(1, width * SCALE))
    else:
        draw.rectangle(scaled, fill=fill, outline=outline, width=max(1, width * SCALE))


def symbol(draw: ImageDraw.ImageDraw, box, kind: str, color=LIGHT_GOLD, accent=CRIMSON) -> None:
    """Draw a compact ancient-world pictogram in an arbitrary bounding box."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    x = lambda p: x0 + p * w
    y = lambda p: y0 + p * h
    lw = max(1, round(min(w, h) / 12))

    if kind == "shield":
        ellipse(draw, (x(.18), y(.06), x(.82), y(.94)), fill=BRONZE, outline=color, width=lw)
        ellipse(draw, (x(.39), y(.35), x(.61), y(.65)), fill=color)
        line(draw, [(x(.50), y(.13)), (x(.50), y(.87))], color, max(1, lw // 2))
    elif kind == "spears":
        line(draw, [(x(.18), y(.88)), (x(.80), y(.10))], color, lw)
        line(draw, [(x(.82), y(.88)), (x(.20), y(.10))], color, lw)
        polygon(draw, [(x(.80), y(.10)), (x(.69), y(.18)), (x(.76), y(.24))], color)
        polygon(draw, [(x(.20), y(.10)), (x(.31), y(.18)), (x(.24), y(.24))], color)
    elif kind == "sword":
        polygon(draw, [(x(.50), y(.03)), (x(.61), y(.18)), (x(.55), y(.70)), (x(.45), y(.70)), (x(.39), y(.18))], color, DARK)
        line(draw, [(x(.27), y(.70)), (x(.73), y(.70))], accent, lw)
        line(draw, [(x(.50), y(.70)), (x(.50), y(.94))], accent, lw)
    elif kind == "bow":
        draw.arc(box_scaled((x(.12), y(.04), x(.72), y(.96))), -75, 75, fill=color, width=lw * SCALE)
        line(draw, [(x(.42), y(.09)), (x(.42), y(.91))], color, max(1, lw // 2))
        line(draw, [(x(.40), y(.50)), (x(.90), y(.50))], accent, lw)
        polygon(draw, [(x(.90), y(.50)), (x(.76), y(.40)), (x(.76), y(.60))], accent)
    elif kind == "helmet":
        draw.pieslice(box_scaled((x(.16), y(.15), x(.84), y(.82))), 180, 360, fill=color)
        rectangle(draw, (x(.17), y(.47), x(.82), y(.59)), color)
        polygon(draw, [(x(.55), y(.50)), (x(.79), y(.50)), (x(.58), y(.92)), (x(.45), y(.92))], fill=accent)
        polygon(draw, [(x(.28), y(.20)), (x(.43), y(.02)), (x(.72), y(.20))], fill=accent)
    elif kind == "crown":
        polygon(draw, [(x(.10), y(.30)), (x(.28), y(.58)), (x(.43), y(.17)), (x(.58), y(.58)), (x(.78), y(.14)), (x(.90), y(.72)), (x(.12), y(.72))], color, DARK)
        rectangle(draw, (x(.13), y(.72), x(.89), y(.88)), accent, color, 1, 1)
    elif kind == "road":
        polygon(draw, [(x(.39), y(.04)), (x(.61), y(.04)), (x(.88), y(.96)), (x(.12), y(.96))], BRONZE, color)
        for p in (.22, .47, .72):
            line(draw, [(x(.48), y(p)), (x(.52), y(p + .10))], color, max(1, lw // 2))
    elif kind == "bridge":
        draw.arc(box_scaled((x(.08), y(.30), x(.92), y(1.02))), 180, 360, fill=color, width=lw * SCALE)
        line(draw, [(x(.08), y(.48)), (x(.92), y(.48))], color, lw)
        line(draw, [(x(.18), y(.48)), (x(.18), y(.91))], color, lw)
        line(draw, [(x(.82), y(.48)), (x(.82), y(.91))], color, lw)
    elif kind == "ship":
        polygon(draw, [(x(.06), y(.62)), (x(.86), y(.62)), (x(.72), y(.88)), (x(.20), y(.88))], accent, color)
        polygon(draw, [(x(.43), y(.14)), (x(.43), y(.61)), (x(.78), y(.55))], color, DARK)
        line(draw, [(x(.43), y(.10)), (x(.43), y(.64))], color, lw)
        for p in (.25, .40, .55, .70):
            line(draw, [(x(p), y(.75)), (x(p - .12), y(.98))], color, max(1, lw // 2))
    elif kind == "wall":
        rectangle(draw, (x(.10), y(.34), x(.90), y(.88)), BRONZE, color, 1)
        for p in (.10, .34, .66):
            rectangle(draw, (x(p), y(.18), x(p + .18), y(.42)), color)
        draw.arc(box_scaled((x(.36), y(.53), x(.64), y(.95))), 180, 360, fill=DARK, width=max(1, lw * SCALE))
    elif kind == "ram":
        rectangle(draw, (x(.14), y(.34), x(.78), y(.67)), BRONZE, color, 1, 2)
        line(draw, [(x(.25), y(.52)), (x(.92), y(.52))], color, lw)
        polygon(draw, [(x(.92), y(.52)), (x(.78), y(.40)), (x(.78), y(.64))], color)
        ellipse(draw, (x(.18), y(.69), x(.39), y(.94)), DARK, color, 1)
        ellipse(draw, (x(.58), y(.69), x(.79), y(.94)), DARK, color, 1)
    elif kind == "column":
        rectangle(draw, (x(.27), y(.15), x(.73), y(.27)), color)
        rectangle(draw, (x(.34), y(.27), x(.66), y(.80)), BRONZE, color, 1)
        rectangle(draw, (x(.23), y(.80), x(.77), y(.92)), color)
        for p in (.41, .50, .59):
            line(draw, [(x(p), y(.30)), (x(p), y(.77))], color, max(1, lw // 3))
    elif kind == "temple":
        polygon(draw, [(x(.08), y(.30)), (x(.50), y(.05)), (x(.92), y(.30))], color)
        rectangle(draw, (x(.08), y(.31), x(.92), y(.41)), accent)
        for p in (.20, .40, .60, .80):
            rectangle(draw, (x(p - .05), y(.41), x(p + .05), y(.83)), color)
        rectangle(draw, (x(.05), y(.83), x(.95), y(.94)), color)
    elif kind == "oath":
        line(draw, [(x(.08), y(.62)), (x(.39), y(.42)), (x(.56), y(.58)), (x(.90), y(.32))], color, lw * 2)
        ellipse(draw, (x(.37), y(.43), x(.60), y(.68)), fill=accent, outline=color, width=1)
    elif kind == "torch":
        line(draw, [(x(.48), y(.42)), (x(.56), y(.94))], color, lw * 2)
        polygon(draw, [(x(.50), y(.48)), (x(.22), y(.28)), (x(.44), y(.04)), (x(.56), y(.24)), (x(.76), y(.08)), (x(.72), y(.39))], accent, color)
    elif kind == "mountain":
        polygon(draw, [(x(.04), y(.88)), (x(.39), y(.16)), (x(.58), y(.54)), (x(.72), y(.28)), (x(.96), y(.88))], BRONZE, color)
        polygon(draw, [(x(.28), y(.39)), (x(.39), y(.16)), (x(.50), y(.38)), (x(.41), y(.33))], IVORY)
    elif kind == "laurel":
        draw.arc(box_scaled((x(.12), y(.08), x(.88), y(.94))), 70, 290, fill=color, width=max(1, lw * SCALE))
        for p in range(5):
            yy = .22 + p * .13
            ellipse(draw, (x(.12 + p*.015), y(yy), x(.33 + p*.015), y(yy+.10)), color)
            ellipse(draw, (x(.67 - p*.015), y(yy), x(.88 - p*.015), y(yy+.10)), color)
    elif kind == "grain":
        line(draw, [(x(.50), y(.10)), (x(.50), y(.94))], color, lw)
        for p in (.24, .40, .56, .72):
            ellipse(draw, (x(.25), y(p-.08), x(.50), y(p+.05)), color)
            ellipse(draw, (x(.50), y(p-.08), x(.75), y(p+.05)), color)
    elif kind == "wagon":
        rectangle(draw, (x(.13), y(.35), x(.76), y(.70)), BRONZE, color, 1, 2)
        polygon(draw, [(x(.18), y(.35)), (x(.30), y(.12)), (x(.66), y(.12)), (x(.75), y(.35))], accent, color)
        ellipse(draw, (x(.16), y(.66), x(.40), y(.94)), DARK, color, 1)
        ellipse(draw, (x(.58), y(.66), x(.82), y(.94)), DARK, color, 1)
    elif kind == "chariot":
        polygon(draw, [(x(.13), y(.31)), (x(.60), y(.31)), (x(.54), y(.70)), (x(.24), y(.70))], accent, color)
        ellipse(draw, (x(.26), y(.60), x(.62), y(.98)), DARK, color, 1)
        line(draw, [(x(.58), y(.43)), (x(.92), y(.25))], color, lw)
        line(draw, [(x(.42), y(.30)), (x(.42), y(.04))], color, lw)
    elif kind == "eye":
        polygon(draw, [(x(.05), y(.50)), (x(.28), y(.24)), (x(.50), y(.17)), (x(.72), y(.24)), (x(.95), y(.50)), (x(.72), y(.76)), (x(.50), y(.83)), (x(.28), y(.76))], color)
        ellipse(draw, (x(.34), y(.27), x(.66), y(.73)), DARK)
        ellipse(draw, (x(.44), y(.40), x(.56), y(.57)), accent)
    elif kind == "tablet":
        rectangle(draw, (x(.18), y(.08), x(.82), y(.92)), BRONZE, color, 1, 3)
        for p in (.28, .45, .62, .79):
            line(draw, [(x(.29), y(p)), (x(.71), y(p))], color, max(1, lw // 2))
    elif kind == "horse":
        ellipse(draw, (x(.22), y(.35), x(.72), y(.73)), color)
        polygon(draw, [(x(.56), y(.41)), (x(.69), y(.08)), (x(.88), y(.18)), (x(.79), y(.55))], color)
        line(draw, [(x(.31), y(.67)), (x(.24), y(.95))], color, lw)
        line(draw, [(x(.62), y(.67)), (x(.72), y(.95))], color, lw)
    else:
        ellipse(draw, (x(.17), y(.17), x(.83), y(.83)), BRONZE, color, lw)
        ellipse(draw, (x(.39), y(.39), x(.61), y(.61)), color)


def medallion(size: tuple[int, int], primary: str, secondary: str | None = None, tint=CRIMSON) -> Image.Image:
    image, draw = canvas(size)
    w, h = size
    d = min(w - 8, h - 4)
    cx, cy = w / 2, h / 2
    ellipse(draw, (cx-d/2, cy-d/2, cx+d/2, cy+d/2), DARK, GOLD, 2)
    ellipse(draw, (cx-d/2+4, cy-d/2+4, cx+d/2-4, cy+d/2-4), tint, BRONZE, 2)
    pad = d * .20
    symbol(draw, (cx-d/2+pad, cy-d/2+pad, cx+d/2-pad, cy+d/2-pad), primary)
    if secondary:
        r = d * .26
        ellipse(draw, (cx+d*.13, cy+d*.13, cx+d*.13+r, cy+d*.13+r), DARK, GOLD, 1)
        symbol(draw, (cx+d*.17, cy+d*.17, cx+d*.17+r*.72, cy+d*.17+r*.72), secondary, IVORY, CRIMSON)
    return downsample(image, size)


FOCUS_ICONS = {
    "awl_generic_council": ("tablet", "oath"), "awl_generic_muster": ("shield", "spears"),
    "awl_generic_fields": ("grain", "road"), "awl_generic_fortifications": ("wall", "ram"),
    "awl_aem_king_of_kings": ("crown", "laurel"), "awl_aem_royal_road": ("road", "crown"),
    "awl_aem_imperial_contingents": ("spears", "crown"), "awl_aem_phoenician_squadrons": ("ship", "crown"),
    "awl_aem_bridge_hellespont": ("bridge", "ship"), "awl_aem_overawe_macedon": ("crown", "mountain"),
    "awl_aem_march_on_hellas": ("road", "spears"), "awl_aem_break_greek_resistance": ("ram", "helmet"),
    "awl_ath_themistoclean_strategy": ("eye", "ship"), "awl_ath_walls_of_wood": ("ship", "wall"),
    "awl_ath_hoplite_muster": ("shield", "helmet"), "awl_ath_evacuate_attica": ("wagon", "temple"),
    "awl_ath_allied_oath": ("oath", "laurel"), "awl_ath_narrow_waters": ("ship", "mountain"),
    "awl_ath_salamis": ("ship", "laurel"), "awl_ath_rebuild_acropolis": ("temple", "column"),
    "awl_spa_gerousia_decides": ("tablet", "helmet"), "awl_spa_peloponnesian_levies": ("spears", "shield"),
    "awl_spa_lacedaemonian_discipline": ("helmet", "laurel"), "awl_spa_hold_thermopylae": ("shield", "mountain"),
    "awl_spa_fortify_isthmus": ("wall", "mountain"), "awl_spa_delay_great_king": ("torch", "crown"),
    "awl_spa_pausanias_command": ("helmet", "crown"), "awl_spa_plataea": ("sword", "laurel"),
    "awl_aem_court_at_susa": ("temple", "crown"), "awl_aem_royal_inspectors": ("eye", "tablet"),
    "awl_aem_tribute_of_nations": ("grain", "crown"), "awl_aem_cappadocian_depots": ("wagon", "mountain"),
    "awl_aem_canal_of_xerxes": ("ship", "road"), "awl_aem_pontoon_engineers": ("bridge", "tablet"),
    "awl_aem_guard_of_ten_thousand": ("spears", "laurel"), "awl_aem_persian_cavalry": ("horse", "crown"),
    "awl_aem_saka_horse_archers": ("bow", "horse"), "awl_aem_carian_counsel": ("eye", "ship"),
    "awl_aem_secure_euboean_waters": ("ship", "shield"), "awl_aem_thessalian_submission": ("oath", "horse"),
    "awl_aem_mardonius_plan": ("tablet", "sword"), "awl_aem_burn_athens": ("torch", "temple"),
    "awl_aem_winter_in_thessaly": ("mountain", "grain"), "awl_aem_plataean_decision": ("sword", "crown"),
    "awl_rme_consuls_274_auc": ("laurel", "tablet"), "awl_rme_senate_and_people": ("temple", "oath"),
    "awl_rme_tribunes_of_the_plebs": ("oath", "tablet"), "awl_rme_settle_levy_dispute": ("shield", "oath"),
    "awl_rme_patrician_authority": ("crown", "column"), "awl_rme_foedus_cassianum": ("oath", "laurel"),
    "awl_rme_hernican_compact": ("oath", "mountain"), "awl_rme_latin_contingents": ("spears", "oath"),
    "awl_rme_fabian_command": ("helmet", "laurel"), "awl_rme_hold_the_army_back": ("shield", "eye"),
    "awl_rme_answer_veientine_cavalry": ("horse", "sword"), "awl_rme_battle_of_veii": ("sword", "wall"),
    "awl_rme_honor_quintus_fabius": ("laurel", "sword"), "awl_rme_guard_the_cremera": ("wall", "horse"),
    "awl_rme_fabian_frontier": ("shield", "wall"), "awl_rme_tiber_grain": ("grain", "ship"),
    "awl_rme_campus_martius": ("spears", "column"), "awl_rme_workshops_of_rome": ("sword", "column"),
    "awl_rme_fortify_janiculum": ("wall", "mountain"), "awl_rme_road_to_veii": ("road", "wall"),
    "awl_rme_citizen_army": ("shield", "laurel"), "awl_rme_centurial_muster": ("spears", "tablet"),
    "awl_rme_field_engineers": ("ram", "road"), "awl_rme_secure_etruscan_frontier": ("wall", "laurel"),
}

TECH_ICONS = {
    "infantry_weapons": ("sword", "shield"), "infantry_weapons1": ("spears", "shield"),
    "improved_infantry_weapons": ("helmet", "sword"), "advanced_infantry_weapons": ("laurel", "sword"),
    "interwar_antiair": ("bow", "eye"), "antiair1": ("bow", "spears"), "antiair2": ("bow", "laurel"),
    "interwar_antitank": ("spears", "wall"), "antitank1": ("spears", "shield"), "antitank2": ("spears", "laurel"),
    "gw_artillery": ("ram", "wall"), "interwar_artillery": ("ram", "shield"), "artillery1": ("ram", "laurel"),
    "support_weapons": ("torch", "shield"), "support_weapons2": ("tablet", "shield"),
    "motorised_infantry": ("wagon", "road"), "mechanised_infantry": ("chariot", "spears"),
    "mechanised_infantry2": ("chariot", "laurel"),
}

IDEA_ICONS = {
    "awl_ancient_logistics": ("wagon", "grain"), "awl_satrapal_system": ("crown", "tablet"),
    "awl_royal_road": ("road", "crown"), "awl_immortals": ("spears", "crown"),
    "awl_phoenician_fleet": ("ship", "crown"), "awl_greek_city_states": ("temple", "oath"),
    "awl_hoplite_reform": ("shield", "spears"), "awl_athenian_fleet": ("ship", "eye"),
    "awl_spartan_discipline": ("helmet", "shield"),
    "awl_aem_royal_inspectors_idea": ("eye", "tablet"), "awl_aem_grand_army": ("spears", "crown"),
    "awl_aem_cavalry_arm": ("horse", "bow"), "awl_aem_canal_engineers": ("bridge", "ship"),
    "awl_aem_carian_counsel_idea": ("eye", "ship"), "awl_rme_consular_command": ("laurel", "helmet"),
    "awl_rme_citizen_levy": ("shield", "oath"), "awl_rme_latin_alliance": ("oath", "spears"),
    "awl_rme_fabian_frontier_idea": ("wall", "laurel"), "awl_rme_field_engineering": ("ram", "road"),
}

DECISION_ICONS = {
    "awl_war_council": ("tablet", "crown"), "awl_muster_levies": ("shield", "spears"),
    "awl_siege_preparations": ("ram", "wall"), "awl_drill_host": ("helmet", "laurel"),
}


def generate_medallions() -> None:
    for name, motifs in FOCUS_ICONS.items():
        save_dds(medallion((100, 88), *motifs), MOD / "gfx/interface/goals" / f"{name}.dds")
    for name, motifs in TECH_ICONS.items():
        save_dds(medallion((64, 64), *motifs, tint=BLUE), MOD / "gfx/interface/technologies" / f"awl_{name}.dds")
    for name, motifs in IDEA_ICONS.items():
        save_dds(medallion((60, 68), *motifs, tint=GREEN), MOD / "gfx/interface/ideas" / f"{name}.dds")
    for name, motifs in DECISION_ICONS.items():
        save_dds(medallion((33, 32), *motifs, tint=BRONZE), MOD / "gfx/interface/decisions" / f"{name}.dds")


def generate_focus_gfx() -> None:
    lines = ["spriteTypes = {", "\t# Generated registrations for every dedicated focus icon."]
    for name in FOCUS_ICONS:
        texture = f"gfx/interface/goals/{name}.dds"
        lines.append(f'\tspriteType = {{ name = "GFX_{name}" texturefile = "{texture}" }}')
    lines.append("")
    for name in FOCUS_ICONS:
        texture = f"gfx/interface/goals/{name}.dds"
        lines.append(
            f'\tSpriteType = {{ name = "GFX_{name}_shine" texturefile = "{texture}" '
            f'effectFile = "gfx/FX/buttonstate.lua" animation = {{ animationmaskfile = "{texture}" '
            'animationtexturefile = "gfx/interface/goals/shine_overlay.dds" animationrotation = -90.0 '
            'animationlooping = no animationtime = 0.75 animationdelay = 0 animationblendmode = "add" '
            'animationtype = "scrolling" } }'
        )
    lines.extend([
        "",
        '\t# Ancient decision/category artwork.',
        '\tspriteType = { name = "GFX_decision_category_awl_war_council" texturefile = "gfx/interface/decisions/awl_war_council.dds" }',
        '\tspriteType = { name = "GFX_decision_awl_muster_levies" texturefile = "gfx/interface/decisions/awl_muster_levies.dds" }',
        '\tspriteType = { name = "GFX_decision_awl_siege_preparations" texturefile = "gfx/interface/decisions/awl_siege_preparations.dds" }',
        '\tspriteType = { name = "GFX_decision_awl_drill_host" texturefile = "gfx/interface/decisions/awl_drill_host.dds" }',
        "}",
    ])
    (MOD / "interface" / "awl_icon_pack.gfx").write_text("\n".join(lines) + "\n", encoding="utf-8")


def flat_emblem(size: tuple[int, int], primary: str, secondary: str | None, variant: int) -> Image.Image:
    image, draw = canvas(size)
    w, h = size
    palette = [LIGHT_GOLD, IVORY, (161, 196, 153, 255), (196, 142, 91, 255)]
    color = palette[variant % len(palette)]
    symbol(draw, (2, 1, w-2, h-1), primary, color, CRIMSON)
    if secondary and w >= 50:
        symbol(draw, (w*.62, h*.53, w*.93, h*.94), secondary, IVORY, CRIMSON)
    return downsample(image, size)


def generate_template_symbols() -> None:
    ids = list(range(44)) + list(range(65, 122))
    # Keep the historical symbol assignment stable when new focus motifs are added.
    motifs = [
        "tablet", "oath", "shield", "spears", "grain", "road", "wall", "ram", "crown", "laurel",
        "ship", "bridge", "mountain", "helmet", "eye", "wagon", "temple", "column", "torch", "sword",
    ]
    large = MOD / "gfx/interface/counters/division_templates_large"
    small = MOD / "gfx/interface/counters/division_templates_small"
    for index, icon_id in enumerate(ids):
        first = motifs[index % len(motifs)]
        second = motifs[(index * 7 + 3) % len(motifs)]
        save_dds(flat_emblem((76, 42), first, second, index), large / f"custom_template_{icon_id:03}.dds")
        save_dds(flat_emblem((30, 12), first, None, index), small / f"custom_template_{icon_id:03}.dds")


def framed_unit_icon(size: tuple[int, int], motif: str) -> Image.Image:
    frame_w = size[0] // 2
    result = Image.new("RGBA", size, (0, 0, 0, 0))
    normal = flat_emblem((frame_w, size[1]), motif, None, 0)
    selected = flat_emblem((frame_w, size[1]), motif, None, 2)
    result.alpha_composite(normal, (0, 0))
    result.alpha_composite(selected, (frame_w, 0))
    return result


def generate_unit_icons() -> None:
    mapping = {
        "infantry": "shield", "cavalry": "horse", "motorized": "wagon", "mechanized": "chariot",
        "art": "ram", "anti_air": "bow", "at": "spears", "marine": "ship", "engineer": "wall",
    }
    large = MOD / "gfx/interface/counters/divisions_large"
    small = MOD / "gfx/interface/counters/divisions_small"
    for name, motif in mapping.items():
        large_names = [f"unit_{name}_icon.dds"]
        if name in {"art", "anti_air", "at"}:
            large_names.append(f"support_unit_{name}_icon.dds")
        for filename in large_names:
            save_dds(framed_unit_icon((152, 42), motif), large / filename)
        save_dds(framed_unit_icon((60, 12), motif), small / f"onmap_unit_{name}_icon.dds")


def generate_equipment_icons() -> None:
    # Wide equipment card used by the production and logistics screens.
    image, draw = canvas((120, 60))
    rectangle(draw, (2, 2, 118, 58), DARK, GOLD, 2, 5)
    rectangle(draw, (7, 7, 113, 53), BLUE, BRONZE, 1, 4)
    symbol(draw, (16, 7, 104, 55), "ship", LIGHT_GOLD, CRIMSON)
    save_dds(downsample(image, (120, 60)), MOD / "gfx/interface/equipment/awl_oared_warship.dds")


def main() -> None:
    generate_medallions()
    generate_focus_gfx()
    generate_template_symbols()
    generate_unit_icons()
    generate_equipment_icons()
    count = len(FOCUS_ICONS) + len(TECH_ICONS) + len(IDEA_ICONS) + len(DECISION_ICONS) + 202 + 22
    print(f"AWL_ICON_PACK=PASS assets={count}")


if __name__ == "__main__":
    main()
