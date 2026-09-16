"""Convert selected ImageGen PNGs into lightweight HOI4 DDS assets."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod" / "Ancient_World_Lite"


def contain(source: Path, size: tuple[int, int], background=(0, 0, 0, 0), padding: int = 2) -> Image.Image:
    image = Image.open(source).convert("RGBA")
    bbox = image.getbbox()
    if bbox:
        image = image.crop(bbox)
    target = Image.new("RGBA", size, background)
    usable = (max(1, size[0] - padding * 2), max(1, size[1] - padding * 2))
    image.thumbnail(usable, Image.Resampling.LANCZOS)
    target.alpha_composite(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return target


def focus_icon(source: Path) -> Image.Image:
    canvas = Image.new("RGBA", (100, 88), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((8, 3, 92, 87), fill=(38, 31, 28, 238), outline=(177, 133, 62, 255), width=4)
    art = contain(source, (78, 70), padding=3)
    canvas.alpha_composite(art, (11, 9))
    return canvas


def save_dds(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGBA").save(path, format="DDS")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bookmark", type=Path, required=True)
    parser.add_argument("--weapons", type=Path, required=True)
    parser.add_argument("--missiles", type=Path, required=True)
    parser.add_argument("--siege", type=Path, required=True)
    parser.add_argument("--chariot", type=Path, required=True)
    parser.add_argument("--leonidas", type=Path, required=True)
    args = parser.parse_args()

    equipment_dir = MOD / "gfx" / "interface" / "equipment"
    focus_dir = MOD / "gfx" / "interface" / "goals"
    event_dir = MOD / "gfx" / "event_pictures"
    leader_dir = MOD / "gfx" / "leaders" / "AWL"

    sources = {
        "awl_melee_weapons": args.weapons,
        "awl_missile_troops": args.missiles,
        "awl_siege_train": args.siege,
        "awl_war_chariot": args.chariot,
        "awl_supply_wagons": args.chariot,
        "awl_camp_equipment": args.weapons,
    }
    for name, source in sources.items():
        save_dds(contain(source, (120, 60), padding=4), equipment_dir / f"{name}.dds")

    focus_sources = {
        "awl_focus_weapons": args.weapons,
        "awl_focus_siege": args.siege,
        "awl_focus_road": args.chariot,
        "awl_focus_fleet": args.bookmark,
        "awl_focus_authority": MOD / "gfx" / "leaders" / "AWL" / "Portrait_Xerxes_I.dds",
    }
    for name, source in focus_sources.items():
        save_dds(focus_icon(source), focus_dir / f"{name}.dds")

    bookmark = Image.open(args.bookmark).convert("RGB")
    ratio = 180 / 104
    crop_w = min(bookmark.width, round(bookmark.height * ratio))
    left = (bookmark.width - crop_w) // 2
    bookmark = bookmark.crop((left, 0, left + crop_w, bookmark.height)).resize((180, 104), Image.Resampling.LANCZOS)
    save_dds(bookmark.convert("RGBA"), MOD / "gfx" / "interface" / "awl_select_date_480.dds")

    event = Image.open(args.bookmark).convert("RGB")
    event_ratio = 474 / 216
    crop_h = min(event.height, round(event.width / event_ratio))
    top = (event.height - crop_h) // 2
    event = event.crop((0, top, event.width, top + crop_h)).resize((474, 216), Image.Resampling.LANCZOS)
    save_dds(event.convert("RGBA"), event_dir / "awl_greco_persian_war.dds")

    portrait = Image.open(args.leonidas).convert("RGBA")
    target_ratio = 156 / 210
    crop_w = min(portrait.width, round(portrait.height * target_ratio))
    left = (portrait.width - crop_w) // 2
    portrait = portrait.crop((left, 0, left + crop_w, portrait.height)).resize((156, 210), Image.Resampling.LANCZOS)
    save_dds(portrait, leader_dir / "Portrait_Leonidas_I.dds")

    print("AWL_GENERATED_ART_IMPORT=PASS")


if __name__ == "__main__":
    main()
