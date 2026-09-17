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

Packaging and validation require no third-party Python packages. Regenerating the map or the deterministic ancient icon pack uses the bundled Codex image/Python runtime.

## وضعیت فارسی

نسخه 0.5.0 شامل نقشه سبک اروپا، شمال آفریقا و خاورمیانه، آغاز تاریخی ۴۸۰ پیش از میلاد، ۱۹ حکومت باستانی و بستهٔ کامل آیکن‌های اختصاصی است. برای هر ۲۸ فوکوس، فناوری‌های قابل دسترس، ایده‌ها و تصمیم‌ها تصویر مستقل ساخته شده و هر ۱۰۱ نماد قابل انتخاب لشکر نیز با نشانه‌های باستانی جایگزین شده است. این تصاویر DDS دوبعدی و کم‌حجم‌اند و هیچ بار پردازشی تازه‌ای هنگام اجرای بازی ایجاد نمی‌کنند. منبع اصلی ماد در پوشه `mod` قرار دارد؛ ساخت و بررسی خودکار می‌تواند در محیط ابری انجام شود و نصب و تست نهایی بازی محلی است.
