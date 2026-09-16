#!/usr/bin/env python3
"""Validate and package Ancient World Lite with only Python's standard library."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod" / "Ancient_World_Lite"
OUTER_DESCRIPTOR = ROOT / "mod" / "Ancient_World_Lite.mod"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()

    subprocess.run([sys.executable, str(ROOT / "tools" / "validate_mod.py")], check=True)

    descriptor = (MOD / "descriptor.mod").read_text(encoding="utf-8-sig")
    match = re.search(r'(?m)^version="([^"]+)"', descriptor)
    if not match:
        raise SystemExit("descriptor.mod has no version")
    version = match.group(1)

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"Ancient_World_Lite_v{version}_HOI4-1.19.zip"

    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(MOD.rglob("*")):
            if path.is_file():
                zf.write(path, Path("Ancient_World_Lite") / path.relative_to(MOD))
        zf.write(OUTER_DESCRIPTOR, "Ancient_World_Lite.mod")

    digest = hashlib.sha256(archive.read_bytes()).hexdigest().upper()
    print(f"PACKAGE={archive}")
    print(f"SIZE_KIB={archive.stat().st_size / 1024:.1f}")
    print(f"SHA256={digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

