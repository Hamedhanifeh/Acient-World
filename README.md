# Ancient World Lite

A lightweight ancient-era total conversion for Hearts of Iron IV `1.19.*`, now featuring a custom regional map and a historical 480 BCE start.

The repository is cloud-ready and contains the canonical mod source, deterministic static validation, packaging automation, compatibility metadata, and a safe local installer. It intentionally excludes the installed game, user saves, logs, generated ZIP packages, and machine-specific paths.

## Cloud workflow

1. Edit only `mod/Ancient_World_Lite/` and `mod/Ancient_World_Lite.mod`.
2. Run `python tools/validate_mod.py`.
3. Run `python tools/package_mod.py`.
4. Sync the repository back to the Windows laptop.
5. Run `powershell -ExecutionPolicy Bypass -File tools/install_local.ps1`.
6. Start a new HOI4 game for the live test.

Packaging and validation require no third-party Python packages. Regenerating the map or importing source art uses the bundled Codex image/Python runtime.

## وضعیت فارسی

نسخه 0.4.3 شامل نقشه سبک اروپا، شمال آفریقا و خاورمیانه، آغاز تاریخی ۴۸۰ پیش از میلاد، ۱۹ حکومت باستانی و تصاویر اختصاصی است. این نسخه همچنین ارجاع‌های ناسازگار آموزش پیش‌فرض HOI4 به نقشهٔ اصلی را حذف می‌کند. منبع اصلی ماد در پوشه `mod` قرار دارد؛ ساخت و بررسی خودکار می‌تواند در محیط ابری انجام شود و نصب و تست نهایی بازی محلی است.
