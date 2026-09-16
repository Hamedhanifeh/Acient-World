"""Generate the lightweight Ancient World regional map.

The generator intentionally uses a low 1024x512 resolution and a coarse province
grid.  This keeps the total conversion fast on low-end machines while retaining
recognisable coastlines from the public-domain Natural Earth 1:110m dataset.

Run with the bundled Codex Python runtime because Pillow and NumPy are required.
The generated files are committed; normal validation and packaging need only the
standard Python library.
"""

from __future__ import annotations

import csv
import json
import math
import shutil
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod" / "Ancient_World_Lite"
MAP = MOD / "map"
STATES = MOD / "history" / "states"
COUNTRY_HISTORY = MOD / "history" / "countries"
UNITS = MOD / "history" / "units"
STRATEGIC = MAP / "strategicregions"
FLAGS = MOD / "gfx" / "flags"
SOURCE = ROOT / "references" / "map" / "ne_110m_land.geojson"

WIDTH = 1024
HEIGHT = 512
LON_MIN, LON_MAX = -20.0, 80.0
LAT_MIN, LAT_MAX = 10.0, 70.0
GRID_COLS, GRID_ROWS = 24, 12
STRATEGIC_REGION_BASE = 1
STRATEGIC_REGION_NAMES = ["Ancient World"]


@dataclass(frozen=True)
class Country:
    tag: str
    name: str
    adjective: str
    color: tuple[int, int, int]
    leader: str
    capital_hint: str


@dataclass(frozen=True)
class StateSeed:
    name: str
    lon: float
    lat: float
    owner: str
    city: str
    importance: int = 2


COUNTRIES = [
    Country("AEM", "Achaemenid Empire", "Achaemenid", (171, 47, 54), "Xerxes I", "Persis"),
    Country("ATH", "Athens", "Athenian", (45, 102, 173), "Themistocles", "Attica"),
    Country("LAC", "Sparta", "Spartan", (125, 28, 32), "Leonidas I", "Laconia"),
    Country("TBE", "Thebes", "Theban", (125, 90, 145), "Theban Council", "Boeotia"),
    Country("MCD", "Kingdom of Macedon", "Macedonian", (124, 77, 45), "Alexander I", "Macedonia"),
    Country("THR", "Thracian Tribes", "Thracian", (153, 112, 61), "Council of Chieftains", "Thrace"),
    Country("ION", "Ionian Cities", "Ionian", (63, 145, 177), "Ionian Council", "Ionia"),
    Country("PHO", "Phoenician Cities", "Phoenician", (114, 62, 137), "Council of Sidon", "Phoenicia"),
    Country("KMT", "Egyptian Satrapy", "Egyptian", (206, 167, 55), "Achaemenes", "Lower Egypt"),
    Country("KPR", "Cypriot Kingdoms", "Cypriot", (70, 153, 129), "Cypriot Council", "Cyprus"),
    Country("PUN", "Carthage", "Carthaginian", (137, 47, 126), "Hamilcar I", "Carthage"),
    Country("SRA", "Syracuse", "Syracusan", (218, 132, 45), "Gelon", "Sicily"),
    Country("RME", "Roman Republic", "Roman", (156, 34, 49), "Roman Senate", "Latium"),
    Country("ETR", "Etruscan League", "Etruscan", (106, 65, 42), "League Council", "Etruria"),
    Country("CEL", "Celtic Peoples", "Celtic", (58, 126, 70), "Council of Druids", "Gaul"),
    Country("IBE", "Iberian Peoples", "Iberian", (170, 107, 49), "Council of Tribes", "Eastern Iberia"),
    Country("SCY", "Scythian Peoples", "Scythian", (191, 126, 59), "Royal Scythians", "Pontic Steppe"),
    Country("LBY", "Libyan Peoples", "Libyan", (186, 151, 86), "Council of Tribes", "Libya"),
    Country("ARB", "Arabian Peoples", "Arabian", (182, 137, 70), "Council of Tribes", "Northern Arabia"),
]


STATE_SEEDS = [
    StateSeed("Britannia", -3.0, 54.0, "CEL", "Camulodunon"),
    StateSeed("Northern Gaul", 1.5, 50.0, "CEL", "Durocorteron"),
    StateSeed("Southern Gaul", 2.0, 45.0, "CEL", "Massalia", 3),
    StateSeed("Germania", 11.0, 52.0, "CEL", "Oppidum"),
    StateSeed("Alpine Lands", 9.0, 47.0, "CEL", "Alpine Oppidum"),
    StateSeed("Western Iberia", -7.0, 40.0, "IBE", "Olisipo"),
    StateSeed("Eastern Iberia", -1.0, 39.5, "IBE", "Saguntum", 3),
    StateSeed("Etruria", 11.0, 43.0, "ETR", "Veii", 3),
    StateSeed("Latium", 12.5, 41.8, "RME", "Rome", 5),
    StateSeed("Magna Graecia", 16.0, 40.0, "SRA", "Taras", 3),
    StateSeed("Sicily", 14.2, 37.4, "SRA", "Syracuse", 5),
    StateSeed("Carthage", 10.2, 36.5, "PUN", "Carthage", 5),
    StateSeed("Numidia", 3.0, 35.0, "PUN", "Cirta", 2),
    StateSeed("Mauretania", -5.0, 33.0, "LBY", "Tingis", 2),
    StateSeed("Libya", 15.0, 29.0, "LBY", "Oea", 2),
    StateSeed("Cyrenaica", 22.0, 32.5, "LBY", "Cyrene", 3),
    StateSeed("Lower Egypt", 30.5, 30.5, "KMT", "Memphis", 5),
    StateSeed("Upper Egypt", 32.5, 24.0, "KMT", "Thebes", 3),
    StateSeed("Illyria", 17.5, 44.0, "THR", "Illyrian Hillfort", 2),
    StateSeed("Dacia", 25.0, 46.0, "THR", "Dacian Hillfort", 2),
    StateSeed("Thrace", 26.0, 42.0, "THR", "Perinthos", 3),
    StateSeed("Macedonia", 22.5, 41.0, "MCD", "Aigai", 4),
    StateSeed("Thessaly", 22.3, 39.6, "TBE", "Larisa", 3),
    StateSeed("Boeotia", 23.3, 38.4, "TBE", "Thebes", 4),
    StateSeed("Attica", 23.8, 38.0, "ATH", "Athens", 5),
    StateSeed("Euboea and the Cyclades", 25.0, 38.0, "ATH", "Chalcis", 3),
    StateSeed("Laconia", 22.5, 36.9, "LAC", "Sparta", 5),
    StateSeed("The Peloponnese", 21.7, 37.8, "LAC", "Corinth", 4),
    StateSeed("Ionia", 27.5, 38.3, "ION", "Sardis", 5),
    StateSeed("Lydia", 29.0, 39.5, "AEM", "Sardis", 4),
    StateSeed("Caria", 28.8, 36.8, "AEM", "Halicarnassus", 3),
    StateSeed("Cappadocia", 35.0, 39.5, "AEM", "Mazaka", 3),
    StateSeed("Cilicia", 35.0, 36.7, "AEM", "Tarsus", 3),
    StateSeed("Armenia", 43.0, 40.0, "AEM", "Erebuni", 3),
    StateSeed("Cyprus", 33.2, 35.0, "KPR", "Salamis", 3),
    StateSeed("Phoenicia", 35.4, 33.7, "PHO", "Sidon", 5),
    StateSeed("Inland Syria", 38.2, 34.5, "AEM", "Damascus", 3),
    StateSeed("Northern Arabia", 40.0, 27.0, "ARB", "Dumah", 2),
    StateSeed("Southern Arabia", 48.0, 18.0, "ARB", "Marib", 3),
    StateSeed("Mesopotamia", 44.0, 33.0, "AEM", "Babylon", 5),
    StateSeed("Media", 49.0, 36.0, "AEM", "Ecbatana", 4),
    StateSeed("Persis", 52.5, 29.5, "AEM", "Persepolis", 5),
    StateSeed("Hyrcania", 54.0, 37.5, "AEM", "Zadracarta", 2),
    StateSeed("Bactrian Marches", 67.0, 36.5, "AEM", "Bactra", 3),
    StateSeed("Pontic Steppe", 34.0, 49.0, "SCY", "Royal Camp", 2),
    StateSeed("Caspian Steppe", 48.0, 49.0, "SCY", "Scythian Camp", 2),
    StateSeed("Northern Forests", 25.0, 56.0, "CEL", "Forest Council", 1),
    StateSeed("Eastern Forests", 42.0, 56.0, "SCY", "Steppe Council", 1),
    StateSeed("Transoxian Marches", 69.0, 47.0, "AEM", "Maracanda", 2),
]


ANCIENT_NAME_POOLS = {
    "persian": {
        "male": ("Artabanes", "Mardonius", "Hydarnes", "Megabyzus", "Gobryas", "Masistes"),
        "female": ("Atossa", "Amestris", "Artystone", "Parysatis"),
        "surnames": ("Achaemenid", "Parsa", "Mede", "Bactrian", "Sogdian"),
    },
    "hellenic": {
        "male": ("Aristides", "Cimon", "Pausanias", "Miltiades", "Leotychidas", "Xanthippus"),
        "female": ("Gorgo", "Elpinice", "Timarete", "Agariste"),
        "surnames": ("Alcmaeonid", "Eurypontid", "Agid", "Philaid", "Athenian", "Lacedaemonian"),
    },
    "thracian": {
        "male": ("Teres", "Sitalces", "Sparadokos", "Seuthes", "Cotys", "Rhesus"),
        "female": ("Bendis", "Abrotonon", "Tyria"),
        "surnames": ("Odrysian", "Getic", "Bessian", "Triballian"),
    },
    "levantine": {
        "male": ("Eshmunazar", "Tabnit", "Bodastart", "Hiram", "Abdemon", "Baaleser"),
        "female": ("Astarte", "Elissa", "Sophonisba", "Batnoam"),
        "surnames": ("Sidonian", "Tyrian", "Byblian", "Cypriot"),
    },
    "egyptian": {
        "male": ("Psamtik", "Pedubast", "Hakor", "Nectanebo", "Djedhor", "Pami"),
        "female": ("Nitocris", "Takhuit", "Udjasu", "Berenib"),
        "surnames": ("Memphite", "Saitic", "Theban", "Naucratite"),
    },
    "italic": {
        "male": ("Aulus", "Gaius", "Lucius", "Marcus", "Publius", "Titus"),
        "female": ("Aemilia", "Claudia", "Cornelia", "Tullia"),
        "surnames": ("Fabius", "Valerius", "Horatius", "Junius", "Tarquinius", "Cloelius"),
    },
    "celtic": {
        "male": ("Brennus", "Ambicatus", "Segovesus", "Bellovesus", "Cativolcus", "Diviciacus"),
        "female": ("Cartimandua", "Chiomara", "Onomaris", "Boudica"),
        "surnames": ("Arvernian", "Aeduan", "Belgae", "Helvetian", "Briton"),
    },
    "iberian": {
        "male": ("Indibilis", "Mandonius", "Istolatius", "Orison", "Audax", "Minurus"),
        "female": ("Himilce", "Iltirta", "Aunia"),
        "surnames": ("Ilergete", "Edetani", "Turdetani", "Celtiberian"),
    },
    "scythian": {
        "male": ("Ariapeithes", "Scyles", "Octamasadas", "Idanthyrsus", "Spargapithes", "Targitaus"),
        "female": ("Tomyris", "Tirgatao", "Oiorpata"),
        "surnames": ("Royal Scythian", "Saka", "Massagetae", "Dahae"),
    },
    "libyan": {
        "male": ("Hanno", "Hasdrubal", "Bomilcar", "Mago", "Naravas", "Mathos"),
        "female": ("Elissa", "Sophonisba", "Salammbo", "Asherah"),
        "surnames": ("Barcid", "Magonid", "Numidian", "Libyan", "Punic"),
    },
    "arabian": {
        "male": ("Karib", "Yada", "Sumuhu", "Ilsharah", "Wahabil", "Abdkarib"),
        "female": ("Shamsi", "Zabibe", "Samsi", "Yati"),
        "surnames": ("Sabaean", "Qatabanian", "Minaean", "Dedanite"),
    },
}

COUNTRY_NAME_POOL = {
    "AEM": "persian",
    "ATH": "hellenic", "LAC": "hellenic", "TBE": "hellenic",
    "MCD": "hellenic", "ION": "hellenic", "SRA": "hellenic",
    "THR": "thracian",
    "PHO": "levantine", "KPR": "levantine",
    "KMT": "egyptian",
    "RME": "italic", "ETR": "italic",
    "CEL": "celtic",
    "IBE": "iberian",
    "SCY": "scythian",
    "PUN": "libyan", "LBY": "libyan",
    "ARB": "arabian",
}


def xy(lon: float, lat: float) -> tuple[int, int]:
    x = round((lon - LON_MIN) / (LON_MAX - LON_MIN) * (WIDTH - 1))
    y = round((LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * (HEIGHT - 1))
    return x, y


def lonlat(x: float, y: float) -> tuple[float, float]:
    lon = LON_MIN + x / (WIDTH - 1) * (LON_MAX - LON_MIN)
    lat = LAT_MAX - y / (HEIGHT - 1) * (LAT_MAX - LAT_MIN)
    return lon, lat


def ensure_clean_dirs() -> None:
    for path in (MAP, STATES, COUNTRY_HISTORY, UNITS, STRATEGIC, FLAGS / "medium", FLAGS / "small"):
        path.mkdir(parents=True, exist_ok=True)
    for path in (STATES, COUNTRY_HISTORY, UNITS, STRATEGIC):
        for file in path.glob("*.txt"):
            file.unlink()
    for path in (FLAGS, FLAGS / "medium", FLAGS / "small"):
        for file in path.glob("*.tga"):
            file.unlink()


def draw_land() -> np.ndarray:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    image = Image.new("1", (WIDTH, HEIGHT), 0)
    draw = ImageDraw.Draw(image)

    def draw_polygon(rings: list[list[list[float]]]) -> None:
        outer = [xy(float(lon), float(lat)) for lon, lat in rings[0]]
        draw.polygon(outer, fill=1)
        for hole in rings[1:]:
            draw.polygon([xy(float(lon), float(lat)) for lon, lat in hole], fill=0)

    for feature in data["features"]:
        geometry = feature["geometry"]
        if geometry["type"] == "Polygon":
            draw_polygon(geometry["coordinates"])
        elif geometry["type"] == "MultiPolygon":
            for polygon in geometry["coordinates"]:
                draw_polygon(polygon)

    # Natural Earth 1:110m omits a few strategically important small islands.
    for lon, lat, radius in [
        (23.5, 38.5, 3), (25.2, 37.0, 3), (28.0, 36.2, 3),
        (26.2, 39.9, 3), (27.1, 38.4, 2), (14.4, 35.9, 2),
    ]:
        x, y = xy(lon, lat)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=1)

    land = np.asarray(image, dtype=np.uint8).astype(bool).copy()

    # Remove raster specks that would become invalid one-pixel provinces. The
    # deliberately restored islands above are large enough to survive.
    visited = np.zeros((HEIGHT, WIDTH), dtype=bool)
    for y0 in range(HEIGHT):
        for x0 in range(WIDTH):
            if visited[y0, x0] or not land[y0, x0]:
                continue
            queue = deque([(x0, y0)])
            visited[y0, x0] = True
            pixels: list[tuple[int, int]] = []
            while queue:
                x, y = queue.popleft()
                pixels.append((x, y))
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < WIDTH and 0 <= ny < HEIGHT and not visited[ny, nx] and land[ny, nx]:
                        visited[ny, nx] = True
                        queue.append((nx, ny))
            if len(pixels) < 16:
                for x, y in pixels:
                    land[y, x] = False

    return land


def province_components(land: np.ndarray) -> tuple[np.ndarray, list[dict]]:
    yy, xx = np.indices((HEIGHT, WIDTH))
    cell_w = WIDTH / GRID_COLS
    cell_h = HEIGHT / GRID_ROWS
    shifted_x = xx + ((yy // cell_h).astype(int) % 2) * (cell_w / 2)
    cols = np.floor(shifted_x / cell_w).astype(int) % GRID_COLS
    rows = np.minimum((yy / cell_h).astype(int), GRID_ROWS - 1)
    cells = rows * GRID_COLS + cols
    key = cells * 2 + land.astype(np.int32)

    provinces = np.zeros((HEIGHT, WIDTH), dtype=np.int32)
    records: list[dict] = []
    visited = np.zeros((HEIGHT, WIDTH), dtype=bool)
    province_id = 0

    for y0 in range(HEIGHT):
        for x0 in range(WIDTH):
            if visited[y0, x0]:
                continue
            target = int(key[y0, x0])
            queue = deque([(x0, y0)])
            visited[y0, x0] = True
            pixels: list[tuple[int, int]] = []
            while queue:
                x, y = queue.popleft()
                pixels.append((x, y))
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < WIDTH and 0 <= ny < HEIGHT and not visited[ny, nx] and int(key[ny, nx]) == target:
                        visited[ny, nx] = True
                        queue.append((nx, ny))

            is_land = bool(target % 2)
            if len(pixels) < 5 and not is_land:
                # Tiny water holes are converted to the surrounding land province.
                for x, y in pixels:
                    land[y, x] = True
                continue

            province_id += 1
            xs = [p[0] for p in pixels]
            ys = [p[1] for p in pixels]
            for x, y in pixels:
                provinces[y, x] = province_id
            records.append({
                "id": province_id,
                "land": is_land,
                "pixels": len(pixels),
                "x": sum(xs) / len(xs),
                "y": sum(ys) / len(ys),
                "coastal": False,
            })

    # Fill any tiny converted holes with an adjacent province id.
    holes = np.argwhere(provinces == 0)
    while len(holes):
        changed = 0
        for y, x in holes:
            candidates = []
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < WIDTH and 0 <= ny < HEIGHT and provinces[ny, nx] > 0:
                    candidates.append(int(provinces[ny, nx]))
            if candidates:
                provinces[y, x] = max(set(candidates), key=candidates.count)
                changed += 1
        if not changed:
            break
        holes = np.argwhere(provinces == 0)

    # Merge cell-edge slivers into an adjacent province of the same type. These
    # can occur where a coarse grid meets a detailed coastline.
    province_land = {r["id"]: r["land"] for r in records}
    for _ in range(4):
        counts = np.bincount(provinces.ravel())
        tiny_ids = [pid for pid in province_land if pid < len(counts) and 0 < counts[pid] <= 8]
        if not tiny_ids:
            break
        for pid in tiny_ids:
            ys, xs = np.where(provinces == pid)
            neighbours: list[int] = []
            for y, x in zip(ys, xs):
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < WIDTH and 0 <= ny < HEIGHT:
                        other = int(provinces[ny, nx])
                        if other != pid and other and province_land.get(other) == province_land[pid]:
                            neighbours.append(other)
            if neighbours:
                replacement = max(set(neighbours), key=neighbours.count)
                provinces[provinces == pid] = replacement

    # Clausewitz rejects a 2x2 block where four province colours meet. Resolve
    # those corner crossings deterministically, including the wrapped map edge.
    for _ in range(12):
        changes = 0
        for y in range(HEIGHT - 1):
            for x in range(WIDTH):
                x2 = (x + 1) % WIDTH
                values = {
                    int(provinces[y, x]), int(provinces[y, x2]),
                    int(provinces[y + 1, x]), int(provinces[y + 1, x2]),
                }
                if len(values) == 4:
                    replacement = int(provinces[y, x2])
                    provinces[y + 1, x2] = replacement
                    land[y + 1, x2] = province_land[replacement]
                    changes += 1
        if changes == 0:
            break

    # Rebuild compact records after geometry repair so centroids and province
    # statistics exactly match the final bitmap.
    old_land = province_land
    existing = [pid for pid in sorted(old_land) if np.any(provinces == pid)]
    remap = {old: new for new, old in enumerate(existing, 1)}
    compact = np.zeros_like(provinces)
    rebuilt: list[dict] = []
    for old_id in existing:
        new_id = remap[old_id]
        mask = provinces == old_id
        compact[mask] = new_id
        ys, xs = np.where(mask)
        centroid_x = float(xs.mean())
        centroid_y = float(ys.mean())
        site_index = int(np.argmin((xs - centroid_x) ** 2 + (ys - centroid_y) ** 2))
        rebuilt.append({
            "id": new_id,
            "land": old_land[old_id],
            "pixels": len(xs),
            "x": centroid_x,
            "y": centroid_y,
            "site_x": int(xs[site_index]),
            "site_y": int(ys[site_index]),
            "coastal": False,
        })
    provinces = compact
    records = rebuilt

    record_by_id = {r["id"]: r for r in records}
    for y in range(HEIGHT):
        for x in range(WIDTH):
            here = int(provinces[y, x])
            other_x = (x + 1) % WIDTH
            others = [(int(provinces[y, other_x]), other_x, y)]
            if y + 1 < HEIGHT:
                others.append((int(provinces[y + 1, x]), x, y + 1))
            for other, neighbour_x, neighbour_y in others:
                if here != other and here and other:
                    a, b = record_by_id[here], record_by_id[other]
                    if a["land"] != b["land"]:
                        if a["land"]:
                            a["coastal"] = True
                            a.setdefault("port_sea", other)
                            a.setdefault("port_x", x)
                            a.setdefault("port_y", y)
                        if b["land"]:
                            b["coastal"] = True
                            b.setdefault("port_sea", here)
                            b.setdefault("port_x", neighbour_x)
                            b.setdefault("port_y", neighbour_y)
    return provinces, records


def province_color(pid: int) -> tuple[int, int, int]:
    return (pid & 255, (pid >> 8) & 255, 1 + ((pid >> 16) & 254))


def terrain_for(lon: float, lat: float, is_land: bool) -> tuple[str, int, int]:
    if not is_land:
        return "ocean", 15, 90
    desert = lat < 33 and (lon > 10 or lon < 0)
    mountain = (
        (5 < lon < 16 and 43 < lat < 48)
        or (18 < lon < 30 and 38 < lat < 44)
        or (30 < lon < 55 and 35 < lat < 43)
        or (45 < lon < 68 and 27 < lat < 38)
    )
    hills = mountain or (lat > 45 and lon > 15)
    forest = lat > 48 and not desert
    if mountain:
        return "mountain", 6, 180
    if hills:
        return "hills", 2, 150
    if desert:
        return "desert", 7, 125
    if forest:
        return "forest", 1, 135
    return "plains", 0, 130


def continent_for(lon: float, lat: float) -> int:
    if lat < 34 and lon < 35:
        return 2  # Africa
    if lon > 29 and lat < 42:
        return 4  # Middle East
    if lon > 40:
        return 3  # Asia
    return 1  # Europe


def save_indexed(path: Path, array: np.ndarray, palette: list[int]) -> None:
    image = Image.fromarray(array.astype(np.uint8), mode="P")
    image.putpalette((palette + [0] * 768)[:768])
    image.save(path)


def write_map_images(provinces: np.ndarray, records: list[dict], land: np.ndarray) -> None:
    rgb = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    terrain = np.full((HEIGHT, WIDTH), 15, dtype=np.uint8)
    height = np.full((HEIGHT, WIDTH), 90, dtype=np.uint8)
    record_by_id = {r["id"]: r for r in records}
    for record in records:
        pid = record["id"]
        mask = provinces == pid
        rgb[mask] = province_color(pid)
        lon, lat = lonlat(record["x"], record["y"])
        terrain_name, terrain_index, elevation = terrain_for(lon, lat, record["land"])
        record["terrain"] = terrain_name
        record["continent"] = continent_for(lon, lat)
        record["lon"] = lon
        record["lat"] = lat
        terrain[mask] = terrain_index
        height[mask] = elevation

    Image.fromarray(rgb, mode="RGB").save(MAP / "provinces.bmp")
    Image.fromarray(height, mode="L").save(MAP / "heightmap.bmp")

    palette = []
    for i in range(256):
        palette.extend((i, i, i))
    save_indexed(MAP / "terrain.bmp", terrain, palette)
    # No decorative city meshes in the lite build. A zero-filled source plus
    # a valid cities.txt header keeps the engine's city loader well-defined.
    cities = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    save_indexed(MAP / "cities.bmp", cities, palette)

    # HOI4 expects a tree-density bitmap at the engine's 1650:5632 scale.
    # Keep it empty in the lite map: forests are represented by terrain while
    # omitting thousands of decorative 3D objects on low-end systems.
    tree_width = round(WIDTH * 1650 / 5632)
    tree_height = round(HEIGHT * 600 / 2048)
    trees = np.zeros((tree_height, tree_width), dtype=np.uint8)
    save_indexed(MAP / "trees.bmp", trees, palette)

    # HOI4 validates the exact semantic river palette, even on maps without
    # drawn rivers. Unused slots retain the engine's near-black marker colour.
    river_palette = [2, 0, 1] * 256
    river_palette[0:3] = [0, 255, 0]
    river_palette[3:6] = [255, 0, 0]
    river_palette[6:9] = [255, 252, 0]
    river_colours = {
        3: (0, 225, 255), 4: (0, 200, 255), 5: (0, 150, 255),
        6: (0, 100, 255), 7: (0, 0, 255), 8: (0, 0, 225),
        9: (0, 0, 200), 10: (0, 0, 150), 11: (0, 0, 100),
        12: (0, 85, 0), 13: (0, 125, 0), 14: (0, 158, 0),
        15: (24, 206, 0), 16: (0, 0, 0),
    }
    for index, colour in river_colours.items():
        river_palette[index * 3:index * 3 + 3] = colour
    river_palette[254 * 3:254 * 3 + 3] = [122, 122, 122]
    river_palette[255 * 3:255 * 3 + 3] = [255, 255, 255]
    rivers = np.where(land, 255, 254).astype(np.uint8)
    river_path = MAP / "rivers.bmp"
    save_indexed(river_path, rivers, river_palette)
    # Pillow writes explicit palette-size values. Clausewitz expects both BMP
    # header fields to be zero (meaning the default 256-colour table).
    river_bytes = bytearray(river_path.read_bytes())
    river_bytes[46:54] = b"\x00" * 8
    river_path.write_bytes(river_bytes)

    # Normal map at half resolution, matching the engine's usual ratio.
    small_height = Image.fromarray(height).resize((WIDTH // 2, HEIGHT // 2), Image.Resampling.BILINEAR)
    h = np.asarray(small_height, dtype=np.float32)
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx / 32.0, -gy / 32.0, np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    normals = np.stack(((nx / norm + 1) * 127.5, (ny / norm + 1) * 127.5, (nz / norm + 1) * 127.5), axis=2)
    Image.fromarray(normals.astype(np.uint8), mode="RGB").save(MAP / "world_normal.bmp")

    with (MAP / "definition.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=";", lineterminator="\n")
        writer.writerow([0, 0, 0, 0, "land", "false", "unknown", 0])
        for record in records:
            r, g, b = province_color(record["id"])
            writer.writerow([
                record["id"], r, g, b,
                "land" if record["land"] else "sea",
                "true" if record["coastal"] else "false",
                record["terrain"], record["continent"],
            ])


def assign_states(records: list[dict]) -> tuple[list[dict], dict[str, int]]:
    state_groups: dict[int, list[int]] = defaultdict(list)
    land_records = [r for r in records if r["land"]]
    for record in land_records:
        best = min(
            range(len(STATE_SEEDS)),
            key=lambda i: ((record["lon"] - STATE_SEEDS[i].lon) * math.cos(math.radians(record["lat"]))) ** 2
            + (record["lat"] - STATE_SEEDS[i].lat) ** 2,
        )
        state_groups[best].append(record["id"])

    state_data: list[dict] = []
    state_id_by_name: dict[str, int] = {}
    record_by_id = {r["id"]: r for r in records}
    next_id = 1
    for seed_index, seed in enumerate(STATE_SEEDS):
        province_ids = state_groups.get(seed_index, [])
        if not province_ids:
            continue
        capital_province = min(
            province_ids,
            key=lambda pid: (record_by_id[pid]["lon"] - seed.lon) ** 2 + (record_by_id[pid]["lat"] - seed.lat) ** 2,
        )
        coastal = any(record_by_id[pid]["coastal"] for pid in province_ids)
        state = {
            "id": next_id,
            "seed": seed,
            "provinces": sorted(province_ids),
            "capital_province": capital_province,
            "coastal": coastal,
        }
        state_data.append(state)
        state_id_by_name[seed.name] = next_id
        next_id += 1
    return state_data, state_id_by_name


def write_states(state_data: list[dict]) -> None:
    for state in state_data:
        seed: StateSeed = state["seed"]
        population = 25000 + len(state["provinces"]) * 12000 + seed.importance * 15000
        category = "town" if seed.importance >= 4 else "rural"
        factories = 2 if seed.importance >= 5 else 1 if seed.importance >= 3 else 0
        buildings = ["\t\t\tinfrastructure = 1"]
        if factories:
            buildings.append(f"\t\t\tarms_factory = {factories}")
        if state["coastal"] and seed.importance >= 3:
            buildings.append("\t\t\tdockyard = 1")
        content = (
            "state = {\n"
            f"\tid = {state['id']}\n"
            f"\tname = \"STATE_{state['id']}\"\n"
            f"\tmanpower = {population}\n"
            f"\tstate_category = {category}\n"
            "\thistory = {\n"
            f"\t\towner = {seed.owner}\n"
            f"\t\tadd_core_of = {seed.owner}\n"
            "\t\tbuildings = {\n" + "\n".join(buildings) + "\n\t\t}\n"
            f"\t\tvictory_points = {{ {state['capital_province']} {seed.importance} }}\n"
            "\t}\n"
            "\tprovinces = { " + " ".join(map(str, state["provinces"])) + " }\n"
            f"\tlocal_supplies = {0.15 + seed.importance * 0.05:.2f}\n"
            "}\n"
        )
        (STATES / f"{state['id']}-{seed.name.replace(' ', '_')}.txt").write_text(content, encoding="utf-8")


def strategic_region_for(record: dict) -> int:
    lon, lat = record["lon"], record["lat"]
    if lon < 12:
        offset = 0 if lat >= 35 else 1
    elif lon < 30:
        offset = 2 if lat >= 40 else 3
    elif lon < 48:
        offset = 4 if lat >= 40 else 5
    else:
        offset = 6 if lat >= 38 else 7
    return STRATEGIC_REGION_BASE + offset


def province_adjacency(provinces: np.ndarray) -> dict[int, set[int]]:
    """Return province neighbours, including the engine's horizontal map wrap."""
    pair_arrays = [
        np.stack((provinces[:, :-1].ravel(), provinces[:, 1:].ravel()), axis=1),
        np.stack((provinces[:-1, :].ravel(), provinces[1:, :].ravel()), axis=1),
        np.stack((provinces[:, -1], provinces[:, 0]), axis=1),
    ]
    pairs = np.concatenate(pair_arrays)
    pairs = np.sort(pairs[pairs[:, 0] != pairs[:, 1]], axis=1)
    pairs = np.unique(pairs, axis=0)
    adjacency: dict[int, set[int]] = defaultdict(set)
    for first, second in pairs:
        first_id, second_id = int(first), int(second)
        adjacency[first_id].add(second_id)
        adjacency[second_id].add(first_id)
    return adjacency


def build_strategic_assignments(
    provinces: np.ndarray,
    records: list[dict],
    state_data: list[dict],
) -> dict[int, int]:
    """Use one connected strategic region for the lightweight first map.

    Split states and disconnected strategic regions are MAP_ERRORs.  The
    regular 1.19 executable can terminate with a stack-buffer-overrun on those
    errors even though debug mode continues.  A single connected region keeps
    all states valid and is intentionally inexpensive for the lite milestone;
    finer air/naval regions can be introduced once state topology is refined.
    """
    adjacency = province_adjacency(provinces)
    province_ids = {record["id"] for record in records}
    reached = set()
    pending = [next(iter(province_ids))]
    while pending:
        province_id = pending.pop()
        if province_id in reached:
            continue
        reached.add(province_id)
        pending.extend((adjacency[province_id] & province_ids) - reached)
    if reached != province_ids:
        raise RuntimeError("Province graph is disconnected")
    return {province_id: STRATEGIC_REGION_BASE for province_id in province_ids}


def weather_text() -> str:
    days = [30, 27, 30, 29, 30, 29, 30, 30, 29, 30, 29, 30]
    temperatures = [(-4, 12), (-3, 14), (1, 18), (5, 23), (9, 28), (13, 33),
                    (16, 36), (16, 36), (12, 31), (7, 26), (2, 19), (-2, 14)]
    blocks = []
    for month, (last_day, temperature) in enumerate(zip(days, temperatures)):
        blocks.append(
            "\t\tperiod = {\n"
            f"\t\t\tbetween = {{ 0.{month} {last_day}.{month} }}\n"
            f"\t\t\ttemperature = {{ {temperature[0]}.0 {temperature[1]}.0 }}\n"
            "\t\t\tno_phenomenon = 0.650\n"
            "\t\t\train_light = 0.250\n"
            "\t\t\train_heavy = 0.050\n"
            "\t\t\tsnow = 0.050\n"
            "\t\t\tblizzard = 0.000\n"
            "\t\t\tarctic_water = 0.000\n"
            "\t\t\tmud = 0.100\n"
            "\t\t\tsandstorm = 0.020\n"
            "\t\t\tmin_snow_level = 0.000\n"
            "\t\t}"
        )
    return "\n".join(blocks)


def write_strategic_regions(records: list[dict], assignments: dict[int, int]) -> None:
    groups: dict[int, list[int]] = defaultdict(list)
    for record in records:
        groups[assignments[record["id"]]].append(record["id"])
    names = {
        STRATEGIC_REGION_BASE + offset: name
        for offset, name in enumerate(STRATEGIC_REGION_NAMES)
    }
    for region_id, province_ids in sorted(groups.items()):
        text = (
            "strategic_region = {\n"
            f"\tid = {region_id}\n"
            f"\tname = \"STRATEGICREGION_{region_id}\"\n"
            "\tprovinces = { " + " ".join(map(str, sorted(province_ids))) + " }\n"
            "\tweather = {\n" + weather_text() + "\n\t}\n"
            "}\n"
        )
        (STRATEGIC / f"{region_id}-{names[region_id].replace(' ', '_')}.txt").write_text(text, encoding="utf-8")


def write_country_files(state_data: list[dict]) -> None:
    common_countries = MOD / "common" / "countries"
    country_tags = MOD / "common" / "country_tags"
    names_dir = MOD / "common" / "names"
    common_countries.mkdir(parents=True, exist_ok=True)
    country_tags.mkdir(parents=True, exist_ok=True)
    names_dir.mkdir(parents=True, exist_ok=True)
    for file in common_countries.glob("*.txt"):
        file.unlink()
    tags = []
    by_owner: dict[str, list[dict]] = defaultdict(list)
    for state in state_data:
        by_owner[state["seed"].owner].append(state)

    portrait = {
        "AEM": "GFX_portrait_awl_xerxes",
        "ATH": "GFX_portrait_awl_themistocles",
        "LAC": "GFX_portrait_awl_leonidas",
    }
    leader_desc = {
        "AEM": "AWL_XERXES_DESC",
        "ATH": "AWL_THEMISTOCLES_DESC",
        "LAC": "AWL_LEONIDAS_DESC",
    }
    for country in COUNTRIES:
        owned = by_owner.get(country.tag, [])
        if not owned:
            continue
        tags.append(f'{country.tag} = "countries/{country.tag} - {country.name}.txt"')
        (common_countries / f"{country.tag} - {country.name}.txt").write_text(
            "graphical_culture = western_european_gfx\n"
            "graphical_culture_2d = western_european_2d\n"
            f"color = {{ {country.color[0]} {country.color[1]} {country.color[2]} }}\n",
            encoding="utf-8",
        )
        capital_state = min(owned, key=lambda s: 0 if s["seed"].name == country.capital_hint else 1)
        picture_line = f"\t\t\tpicture = {portrait[country.tag]}\n" if country.tag in portrait else ""
        diplomacy = ""
        if country.tag == "AEM":
            diplomacy = (
                "set_autonomy = { target = ION autonomous_state = autonomy_puppet }\n"
                "set_autonomy = { target = PHO autonomous_state = autonomy_puppet }\n"
                "set_autonomy = { target = KMT autonomous_state = autonomy_puppet }\n"
                "set_autonomy = { target = KPR autonomous_state = autonomy_puppet }\n"
            )
        elif country.tag == "LAC":
            diplomacy = (
                "create_faction = awl_hellenic_league\n"
                "add_to_faction = ATH\n"
            )
        history = (
            f"capital = {capital_state['id']}\n"
            "set_politics = { ruling_party = neutrality elections_allowed = no }\n"
            "set_popularities = { neutrality = 100 }\n"
            "set_technology = {\n"
            "\tawl_levy_arms = 1\n"
            "\tawl_field_panoply = 1\n"
            "\tawl_missile_levies = 1\n"
            "\tawl_long_spear_wall = 1\n"
            "\tawl_siege_parties = 1\n"
            "\tawl_camp_support = 1\n"
            "\tawl_supply_wagons = 1\n"
            "}\n"
            "create_country_leader = {\n"
            f"\tname = \"{country.leader}\"\n"
            f"\tdesc = \"{leader_desc.get(country.tag, f'AWL_{country.tag}_LEADER_DESC')}\"\n"
            + picture_line +
            "\texpire = \"300.1.1\"\n"
            "\tideology = despotism\n"
            "\ttraits = { }\n"
            "}\n"
            f"set_oob = \"{country.tag}_274\"\n"
            + diplomacy
        )
        (COUNTRY_HISTORY / f"{country.tag} - {country.name}.txt").write_text(history, encoding="utf-8")

        # A compact, faction-appropriate army.  Every country receives one template
        # and one to four divisions, avoiding the thousands of units of vanilla.
        division_count = 4 if country.tag == "AEM" else 3 if country.tag in {"ATH", "LAC", "PUN"} else 1
        template_name = "Hoplite Taxis" if country.tag in {"ATH", "LAC", "TBE", "SRA", "ION"} else "Spear Levy"
        template = (
            "division_template = {\n"
            f"\tname = \"{template_name}\"\n"
            "\tregiments = {\n"
            "\t\tinfantry = { x = 0 y = 0 }\n"
            "\t\tinfantry = { x = 0 y = 1 }\n"
            "\t\tinfantry = { x = 1 y = 0 }\n"
            "\t}\n"
            "}\n"
            "units = {\n"
        )
        for index in range(division_count):
            location = owned[index % len(owned)]["capital_province"]
            template += (
                "\tdivision = {\n"
                f"\t\tname = \"{country.adjective} Host {index + 1}\"\n"
                f"\t\tlocation = {location}\n"
                f"\t\tdivision_template = \"{template_name}\"\n"
                "\t\tstart_experience_factor = 0.15\n"
                "\t}\n"
            )
        template += "}\n"
        (UNITS / f"{country.tag}_274.txt").write_text(template, encoding="utf-8")

    (country_tags / "00_awl_countries.txt").write_text("\n".join(tags) + "\n", encoding="utf-8")
    name_blocks = []
    for country in COUNTRIES:
        pool = ANCIENT_NAME_POOLS[COUNTRY_NAME_POOL[country.tag]]
        quoted = {
            category: " ".join(f'"{value}"' for value in values)
            for category, values in pool.items()
        }
        name_blocks.append(
            f'{country.tag} = {{\n'
            f'\tmale = {{ names = {{ {quoted["male"]} }} }}\n'
            f'\tfemale = {{ names = {{ {quoted["female"]} }} }}\n'
            f'\tsurnames = {{ {quoted["surnames"]} }}\n'
            '\tcallsigns = { }\n'
            '\tprefix = o_operation\n'
            '\toperation = { 0 = { o_default_operation } }\n'
            '}\n'
        )
    (names_dir / "00_awl_names.txt").write_text("\n".join(name_blocks), encoding="utf-8")


def draw_symbol(draw: ImageDraw.ImageDraw, tag: str, size: tuple[int, int], color: tuple[int, int, int]) -> None:
    w, h = size
    cx, cy = w // 2, h // 2
    ink = (234, 205, 126)
    if tag in {"AEM", "PHO", "KMT", "ION", "KPR"}:
        draw.ellipse((cx - h // 5, cy - h // 5, cx + h // 5, cy + h // 5), outline=ink, width=max(1, h // 14))
        draw.line((cx - h // 3, cy, cx + h // 3, cy), fill=ink, width=max(1, h // 12))
        draw.polygon([(cx, cy - h // 3), (cx - h // 7, cy), (cx + h // 7, cy)], fill=ink)
    elif tag in {"ATH", "LAC", "TBE", "MCD", "SRA"}:
        draw.ellipse((cx - h // 4, cy - h // 4, cx + h // 4, cy + h // 4), outline=ink, width=max(1, h // 12))
        draw.line((cx, cy - h // 3, cx, cy + h // 3), fill=ink, width=max(1, h // 13))
        draw.line((cx - h // 4, cy, cx + h // 4, cy), fill=ink, width=max(1, h // 13))
    else:
        draw.polygon([(cx, cy - h // 3), (cx + h // 3, cy), (cx, cy + h // 3), (cx - h // 3, cy)], outline=ink)
        draw.ellipse((cx - h // 10, cy - h // 10, cx + h // 10, cy + h // 10), fill=ink)


def write_flags() -> None:
    for country in COUNTRIES:
        for size, directory in [((82, 52), FLAGS), ((41, 26), FLAGS / "medium"), ((10, 7), FLAGS / "small")]:
            image = Image.new("RGB", size, country.color)
            draw = ImageDraw.Draw(image)
            border = max(1, size[1] // 18)
            draw.rectangle((border, border, size[0] - border - 1, size[1] - border - 1), outline=(43, 31, 24), width=border)
            draw_symbol(draw, country.tag, size, country.color)
            image.convert("RGBA").save(directory / f"{country.tag}.tga")


def write_map_text(
    records: list[dict],
    state_data: list[dict],
    strategic_assignments: dict[int, int],
) -> None:
    (MAP / "default.map").write_text(
        'definitions = "definition.csv"\n'
        'provinces = "provinces.bmp"\n'
        'positions = "positions.txt"\n'
        'terrain = "terrain.bmp"\n'
        'rivers = "rivers.bmp"\n'
        'heightmap = "heightmap.bmp"\n'
        'tree_definition = "trees.bmp"\n'
        'continent = "continent.txt"\n'
        'adjacency_rules = "adjacency_rules.txt"\n'
        'adjacencies = "adjacencies.csv"\n'
        'ambient_object = "ambient_object.txt"\n'
        'seasons = "seasons.txt"\n'
        '\n'
        'tree = { 3 4 7 10 }\n',
        encoding="utf-8",
    )
    (MAP / "continent.txt").write_text(
        "continents = { europe africa asia middle_east north_america south_america australia }\n",
        encoding="utf-8",
    )
    (MAP / "colors.txt").write_text(
        "\n".join(
            f"color = {{ {48 + (index * 73) % 176} {48 + (index * 109) % 176} {48 + (index * 151) % 176} }}"
            for index in range(512)
        )
        + "\n",
        encoding="utf-8",
    )
    (MAP / "adjacencies.csv").write_text(
        "From;To;Type;Through;start_x;start_y;stop_x;stop_y;adjacency_rule_name;Comment\n"
        "-1;-1;;-1;-1;-1;-1;-1;-1;\n",
        encoding="utf-8",
    )
    (MAP / "adjacency_rules.txt").write_text("# No artificial canals or scripted straits in the lite map.\n", encoding="utf-8")
    (MAP / "ambient_object.txt").write_text("# Intentionally empty for performance.\n", encoding="utf-8")
    (MAP / "positions.txt").write_text("", encoding="utf-8")
    (MAP / "railways.txt").write_text("", encoding="utf-8")
    province_state = {
        province_id: state["id"]
        for state in state_data
        for province_id in state["provinces"]
    }
    record_by_id = {record["id"]: record for record in records}
    building_rows = [
        f'{province_state[record["id"]]};naval_base_spawn;{record["port_x"]:.2f};10.00;'
        f'{HEIGHT - 1 - record["port_y"]:.2f};0.00;{record["id"]}'
        for record in records
        if record["coastal"]
    ]
    for state in state_data:
        capital = record_by_id[state["capital_province"]]
        capital_x = capital["site_x"]
        capital_z = HEIGHT - 1 - capital["site_y"]
        building_rows.extend([
            f'{state["id"]};air_base;{capital_x:.2f};10.00;{capital_z:.2f};0.00;0',
            f'{state["id"]};rocket_site_spawn;{capital_x:.2f};10.00;{capital_z:.2f};2.10;0',
        ])
        site_provinces = state["provinces"][:3]
        while len(site_provinces) < 3:
            site_provinces.append(state["capital_province"])
        for index, province_id in enumerate(site_provinces):
            site = record_by_id[province_id]
            building_rows.append(
                f'{state["id"]};anti_air_building;{site["site_x"]:.2f};10.00;'
                f'{HEIGHT - 1 - site["site_y"]:.2f};{index * 2.10:.2f};0'
            )
    (MAP / "buildings.txt").write_text(
        "\n".join(building_rows),
        encoding="utf-8",
    )
    (MAP / "unitstacks.txt").write_text(
        "\n".join(
            f'{record["id"]};0;{record["site_x"]:.2f};10.00;'
            f'{HEIGHT - 1 - record["site_y"]:.2f};0.00;0.00'
            for record in records
            if record["land"]
        )
        + "\n",
        encoding="utf-8",
    )
    region_points: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for record in records:
        region_points[strategic_assignments[record["id"]]].append(
            (record["x"], HEIGHT - 1 - record["y"])
        )
    weather_positions = []
    for region_id, points in sorted(region_points.items()):
        x = sum(point[0] for point in points) / len(points)
        z = sum(point[1] for point in points) / len(points)
        weather_positions.append(f"{region_id};{x:.2f};10.00;{z:.2f};small")
    (MAP / "weatherpositions.txt").write_text("\n".join(weather_positions) + "\n", encoding="utf-8")
    (MAP / "seasons.txt").write_text(
        "winter = { start_date=00.12.01 end_date=00.02.15 }\n"
        "spring = { start_date=00.02.16 end_date=00.05.15 }\n"
        "summer = { start_date=00.05.16 end_date=00.09.15 }\n"
        "autumn = { start_date=00.09.16 end_date=00.11.30 }\n",
        encoding="utf-8",
    )
    (MAP / "cities.txt").write_text(
        'types_source = "map/cities.bmp"\n'
        "pixel_step_x = 2\n"
        "pixel_step_y = 2\n",
        encoding="utf-8",
    )
    (MAP / "supply_nodes.txt").write_text(
        "\n".join(f"1 {state['capital_province']}" for state in state_data if state["seed"].importance >= 4) + "\n",
        encoding="utf-8",
    )


def write_localisation(state_data: list[dict]) -> None:
    lines = ["l_english:"]
    for country in COUNTRIES:
        lines.extend([
            f' {country.tag}:0 "{country.name}"',
            f' {country.tag}_DEF:0 "{country.name}"',
            f' {country.tag}_ADJ:0 "{country.adjective}"',
            f' AWL_{country.tag}_LEADER_DESC:0 "Leader of {country.name} at the opening of the 480 BCE campaign."',
        ])
    for state in state_data:
        lines.append(f' STATE_{state["id"]}:0 "{state["seed"].name}"')
        lines.append(f' VICTORY_POINTS_{state["capital_province"]}:0 "{state["seed"].city}"')
    for index, name in enumerate(STRATEGIC_REGION_NAMES, STRATEGIC_REGION_BASE):
        lines.append(f' STRATEGICREGION_{index}:0 "{name}"')
    target = MOD / "localisation" / "english" / "awl_map_l_english.yml"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"\xef\xbb\xbf" + ("\n".join(lines) + "\n").encode("utf-8"))


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"Missing Natural Earth source: {SOURCE}")
    ensure_clean_dirs()
    land = draw_land()
    provinces, records = province_components(land)
    write_map_images(provinces, records, land)
    state_data, _ = assign_states(records)
    strategic_assignments = build_strategic_assignments(provinces, records, state_data)
    write_states(state_data)
    write_strategic_regions(records, strategic_assignments)
    write_country_files(state_data)
    write_flags()
    write_map_text(records, state_data, strategic_assignments)
    write_localisation(state_data)
    print(f"AWL_MAP_GENERATION=PASS provinces={len(records)} states={len(state_data)} countries={len(COUNTRIES)}")


if __name__ == "__main__":
    main()
