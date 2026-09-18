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

نسخه 1.0.0 شامل نقشه سبک اروپا، شمال آفریقا و خاورمیانه، آغاز تاریخی ۴۸۰ پیش از میلاد، ۱۹ حکومت باستانی، فرماندهان تاریخی با پرتره‌های اختصاصی، درخت ۲۴ فوکوسی هخامنشی و درخت ۲۴ فوکوسی روم است. چهار رنگ‌بندی فرهنگی هخامنشی، یونانی، مدیترانهٔ غربی و قبیله‌ای جای سرباز تفنگ‌دار را گرفته‌اند. فوکوس‌ها، فناوری‌ها، ایده‌ها، تصمیم‌ها و نمادهای لشکر تصویر مستقل باستانی دارند. سامانه‌های گیم‌پلی اکنون برای نیزه‌داران، کمانداران، سواره‌نظام، ارابه‌ها، لجستیک جاده‌ای و ناوگان‌های پارویی بالانس شده‌اند؛ سوخت از چرخهٔ اقتصاد باستانی حذف شده و هشت قدرت دریایی ناوگان آغازین تریرم و پنتکونتر دارند. راهنمای سبک هوش مصنوعی نیز رقابت‌های تاریخی هخامنشی-یونانی، روم-ویئی و کارتاژ-سیراکوز را دنبال می‌کند. منبع اصلی ماد در پوشه `mod` قرار دارد؛ ساخت و بررسی خودکار می‌تواند در محیط ابری انجام شود و نصب و تست نهایی بازی محلی است.
