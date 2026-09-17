"""Crop ImageGen leader paintings into HOI4's lightweight 156x210 DDS format."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "art_sources" / "v0.8" / "leaders"
OUTPUT_DIR = ROOT / "mod" / "Ancient_World_Lite" / "gfx" / "leaders" / "AWL"


def crop_portrait(source: Path) -> Image.Image:
    image = Image.open(source).convert("RGBA")
    target_ratio = 156 / 210
    source_ratio = image.width / image.height
    if source_ratio > target_ratio:
        width = round(image.height * target_ratio)
        left = (image.width - width) // 2
        image = image.crop((left, 0, left + width, image.height))
    else:
        height = round(image.width / target_ratio)
        top = max(0, (image.height - height) // 3)
        image = image.crop((0, top, image.width, top + height))
    return image.resize((156, 210), Image.Resampling.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, default=SOURCE_DIR)
    args = parser.parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    count = 0
    for source in sorted(args.source_dir.glob("Portrait_*.png")):
        target = OUTPUT_DIR / f"{source.stem}.dds"
        crop_portrait(source).save(target, format="DDS")
        count += 1
    print(f"AWL_LEADER_PORTRAITS={count}")


if __name__ == "__main__":
    main()
