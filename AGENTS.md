# Ancient World Lite agent instructions

## Project layout

- Treat `mod/Ancient_World_Lite/` as the canonical mod source.
- Treat `mod/Ancient_World_Lite.mod` as the canonical launcher descriptor.
- Never edit `outputs/` directly. It contains generated user deliverables.
- Do not depend on a locally installed copy of Hearts of Iron IV in cloud work.

## Compatibility and scope

- Target Hearts of Iron IV `1.19.*`; the verified local build is `1.19.0.0.5a1c` (Operation Postern).
- Keep the mod lightweight: avoid daily, weekly, and monthly scripted loops.
- Preserve UTF-8 BOM in all localisation `.yml` files.
- Preserve the 156x210, 32-bit DDS leader portrait format.
- Do not add a custom map unless the requested milestone explicitly includes it.
- Do not copy the full installed game into this repository.

## Required checks

Run these commands after every material change:

```text
python tools/validate_mod.py
python tools/package_mod.py
```

The validator must pass before a package is delivered. Installation and live in-game testing remain local-only steps.

