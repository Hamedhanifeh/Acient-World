# Ancient World Lite

A lightweight ancient-era total-conversion foundation for Hearts of Iron IV `1.19.*`.

The repository is cloud-ready and contains the canonical mod source, deterministic static validation, packaging automation, compatibility metadata, and a safe local installer. It intentionally excludes the installed game, user saves, logs, generated ZIP packages, and machine-specific paths.

## Cloud workflow

1. Edit only `mod/Ancient_World_Lite/` and `mod/Ancient_World_Lite.mod`.
2. Run `python tools/validate_mod.py`.
3. Run `python tools/package_mod.py`.
4. Sync the repository back to the Windows laptop.
5. Run `powershell -ExecutionPolicy Bypass -File tools/install_local.ps1`.
6. Start a new HOI4 game for the live test.

No third-party Python packages are required.

## وضعیت فارسی

منبع اصلی ماد در پوشه `mod` قرار دارد. ساخت و بررسی خودکار می‌تواند در محیط ابری انجام شود؛ فقط نصب نهایی و اجرای واقعی بازی روی لپ‌تاپ باقی می‌ماند.

