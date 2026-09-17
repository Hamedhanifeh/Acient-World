#!/usr/bin/env python3
"""Build the lightweight Ancient World Lite unit-model accessory pack.

The generated spear and shield use the native Clausewitz mesh container but
contain only original primitive geometry.  Cultural body textures are compact
recolours of the locally installed generic HOI4 infantry diffuse map; the
finished DDS files are checked into the mod, so packaging never needs the game.
"""

from __future__ import annotations

import argparse
import math
import struct
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "mod" / "Ancient_World_Lite" / "gfx" / "models" / "units" / "ancient"


def _string(value: str) -> bytes:
    return value.encode("latin-1")


def _data(values: list[int] | list[float] | list[str]) -> bytes:
    if not values:
        return b""
    if all(isinstance(v, int) for v in values):
        return b"i" + struct.pack("<i", len(values)) + struct.pack(f"<{len(values)}i", *values)
    if all(isinstance(v, float) for v in values):
        return b"f" + struct.pack("<i", len(values)) + struct.pack(f"<{len(values)}f", *values)
    if all(isinstance(v, str) for v in values) and len(values) == 1:
        raw = _string(values[0])
        return b"s" + struct.pack("<ii", 1, len(raw) + 1) + raw + b"\0"
    raise TypeError(f"Unsupported PDX data: {values[:3]}")


def _prop(name: str, values: list[int] | list[float] | list[str]) -> bytes:
    raw_name = _string(name)
    return b"!" + struct.pack("b", len(raw_name)) + raw_name + _data(values)


def _obj(depth: int, name: str) -> bytes:
    return b"[" * depth + _string(name) + b"\0"


def write_mesh(path: Path, shape: str, vertices: list[float], normals: list[float],
               tangents: list[float], uvs: list[float], triangles: list[int],
               diffuse: str) -> None:
    xs, ys, zs = vertices[0::3], vertices[1::3], vertices[2::3]
    blob = bytearray(b"@@b@")
    blob += _prop("pdxasset", [1, 0])
    blob += _obj(1, "object")
    blob += _obj(2, shape)
    blob += _obj(3, "mesh")
    for key, value in (("p", vertices), ("n", normals), ("ta", tangents),
                       ("u0", uvs), ("tri", triangles)):
        blob += _prop(key, value)
    blob += _obj(4, "aabb")
    blob += _prop("min", [float(min(xs)), float(min(ys)), float(min(zs))])
    blob += _prop("max", [float(max(xs)), float(max(ys)), float(max(zs))])
    blob += _obj(4, "material")
    blob += _prop("shader", ["PdxMeshAdvanced"])
    blob += _prop("diff", [diffuse])
    blob += _prop("n", ["nospec.dds"])
    blob += _prop("spec", ["nospec.dds"])
    blob += _obj(1, "locator")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)


def add_triangle(vertices, normals, tangents, uvs, triangles, points, normal, tex):
    start = len(vertices) // 3
    for point, uv in zip(points, tex):
        vertices.extend(float(v) for v in point)
        normals.extend(float(v) for v in normal)
        tangents.extend((1.0, 0.0, 0.0, 1.0))
        uvs.extend(float(v) for v in uv)
    triangles.extend((start, start + 1, start + 2))


def spear_geometry() -> tuple[list[float], ...]:
    v: list[float] = []
    n: list[float] = []
    t: list[float] = []
    u: list[float] = []
    tri: list[int] = []
    sides, radius, low, high = 8, 0.055, -3.2, 3.0
    for i in range(sides):
        a0, a1 = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
        p0 = (radius * math.cos(a0), radius * math.sin(a0), low)
        p1 = (radius * math.cos(a1), radius * math.sin(a1), low)
        p2 = (radius * math.cos(a1), radius * math.sin(a1), high)
        p3 = (radius * math.cos(a0), radius * math.sin(a0), high)
        normal = (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0.0)
        add_triangle(v, n, t, u, tri, (p0, p1, p2), normal, ((0, 0), (1, 0), (1, 1)))
        add_triangle(v, n, t, u, tri, (p0, p2, p3), normal, ((0, 0), (1, 1), (0, 1)))
        tip = (0.0, 0.0, 3.85)
        edge0 = (0.17 * math.cos(a0), 0.17 * math.sin(a0), high)
        edge1 = (0.17 * math.cos(a1), 0.17 * math.sin(a1), high)
        add_triangle(v, n, t, u, tri, (edge0, edge1, tip), normal, ((0, 0), (1, 0), (.5, 1)))
    return v, n, t, u, tri


def shield_geometry() -> tuple[list[float], ...]:
    v: list[float] = []
    n: list[float] = []
    t: list[float] = []
    u: list[float] = []
    tri: list[int] = []
    sides, radius, front, back = 20, 1.08, 0.10, -0.10
    for i in range(sides):
        a0, a1 = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
        e0 = (radius * math.cos(a0), radius * math.sin(a0))
        e1 = (radius * math.cos(a1), radius * math.sin(a1))
        add_triangle(v, n, t, u, tri, ((0, 0, front), (*e0, front), (*e1, front)),
                     (0, 0, 1), ((.5, .5), ((e0[0] / radius + 1) / 2, (e0[1] / radius + 1) / 2),
                                  ((e1[0] / radius + 1) / 2, (e1[1] / radius + 1) / 2)))
        add_triangle(v, n, t, u, tri, ((0, 0, back), (*e1, back), (*e0, back)),
                     (0, 0, -1), ((.5, .5), (0, 0), (1, 0)))
        side_normal = (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)
        add_triangle(v, n, t, u, tri, ((*e0, back), (*e1, back), (*e1, front)), side_normal,
                     ((0, 0), (1, 0), (1, 1)))
        add_triangle(v, n, t, u, tri, ((*e0, back), (*e1, front), (*e0, front)), side_normal,
                     ((0, 0), (1, 1), (0, 1)))
    return v, n, t, u, tri


def save_accessory_textures() -> None:
    wood = Image.new("RGBA", (64, 64), (91, 52, 25, 255))
    draw = ImageDraw.Draw(wood)
    for x in range(0, 64, 7):
        draw.line((x, 0, x + 12, 64), fill=(126, 77, 34, 255), width=2)
    wood.save(MODEL_DIR / "awl_spear_diffuse.dds", format="DDS")

    shield = Image.new("RGBA", (128, 128), (128, 72, 30, 255))
    draw = ImageDraw.Draw(shield)
    draw.ellipse((5, 5, 122, 122), fill=(151, 91, 38, 255), outline=(235, 194, 91, 255), width=8)
    draw.ellipse((45, 45, 83, 83), fill=(225, 174, 63, 255), outline=(83, 37, 22, 255), width=4)
    draw.line((64, 10, 64, 118), fill=(104, 46, 25, 255), width=4)
    shield.save(MODEL_DIR / "awl_round_shield_diffuse.dds", format="DDS")


def recolour_body(source: Path, name: str, dark: tuple[int, int, int], light: tuple[int, int, int],
                  accent: tuple[int, int, int]) -> None:
    image = Image.open(source).convert("RGBA")
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            # Preserve the face and hair island. Everything else becomes cloth,
            # leather and bronze while retaining the baked folds and shading.
            if x >= 176 and 92 <= y <= 193:
                continue
            lum = (r * 30 + g * 59 + b * 11) / 100 / 255
            mix = min(1.0, max(0.0, lum * 1.35))
            nr = round(dark[0] * (1 - mix) + light[0] * mix)
            ng = round(dark[1] * (1 - mix) + light[1] * mix)
            nb = round(dark[2] * (1 - mix) + light[2] * mix)
            pixels[x, y] = (nr, ng, nb, a)
    draw = ImageDraw.Draw(image, "RGBA")
    # Gold/bronze bands land on the torso and skirt UV islands.
    draw.rectangle((67, 176, 177, 183), fill=(*accent, 210))
    draw.rectangle((67, 231, 177, 237), fill=(*accent, 190))
    draw.ellipse((80, 5, 140, 46), outline=(*accent, 210), width=4)
    image.save(MODEL_DIR / name, format="DDS")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-dir", type=Path, required=True)
    args = parser.parse_args()
    source = args.game_dir / "gfx" / "models" / "units" / "western_europe_infantry_diffuse.dds"
    if not source.is_file():
        raise SystemExit(f"Missing HOI4 infantry texture: {source}")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    write_mesh(MODEL_DIR / "awl_spear.mesh", "awl_spear_shape", *spear_geometry(), "awl_spear_diffuse.dds")
    write_mesh(MODEL_DIR / "awl_round_shield.mesh", "awl_round_shield_shape", *shield_geometry(),
               "awl_round_shield_diffuse.dds")
    save_accessory_textures()
    palettes = {
        "awl_achaemenid_infantry_diffuse.dds": ((54, 22, 25), (173, 72, 55), (226, 181, 74)),
        "awl_hellenic_infantry_diffuse.dds": ((26, 42, 55), (96, 128, 136), (219, 178, 75)),
        "awl_western_infantry_diffuse.dds": ((58, 25, 22), (145, 76, 48), (202, 157, 74)),
        "awl_tribal_infantry_diffuse.dds": ((28, 45, 31), (94, 112, 66), (181, 137, 65)),
    }
    for filename, palette in palettes.items():
        recolour_body(source, filename, *palette)
    print(f"ANCIENT_UNIT_MODEL_PACK=PASS files={len(list(MODEL_DIR.iterdir()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
