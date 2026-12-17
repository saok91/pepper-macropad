# کنترل طراحی Pepper

[طرح برد](../kicad/pepper/pepper.kicad_pcb) و [شماتیک](../kicad/pepper/pepper.kicad_sch) مبنای ساخت‌اند. گزارش‌های [ERC](final/erc.json)، [DRC](final/drc.json) و [کنترل مستقل](final/verification.json) خطا، هشدار، اتصال باز یا مغایرت شماتیک نشان نمی‌دهند. [نمای رو](final/front.png) و [نمای پشت](final/back.png) برای بازبینی‌اند.

در SW11 و SW17 جهت سوکت‌ها نسبت به سایر کلیدها ۹۰ درجه پادساعت‌گرد است. از [پلیت با برش یکپارچهٔ کلیدهای عمودی](../plate/README.md) استفاده کنید. پیش از سفارش [بررسی XIAO و کانکتور باتری](plus.md) و [راهنمای مونتاژ و آزمون](../docs/assembly.md) را بخوانید. عملکرد BLE و جاخوردن فیزیکی هنوز به نمونه نیاز دارند.

## بازتولید

از ریشهٔ مخزن با KiCad 10 و Python اجرا کنید.

```powershell
pwsh -NoProfile -File review/run-checks.ps1
python plate/generate_plate.py
python plate/check_plate.py
python plate/full_drawing.py
python case/build.py
python fab/package.py
```

کنترل مستقل اتصال ۱۷ کلید، دیودها، نمایشگر، باتری، جهت سوکت‌ها و ابعاد برد را بررسی می‌کند. فایل `pad-geometry.json` برای هر فوت‌پرینت اثرانگشت شماره، مختصات، ابعاد، سوراخ، جهت و لایه‌های پدها را نگه می‌دارد. پس از تغییر عمدی هندسه، اختلاف‌ها را بازبینی و فقط موارد تأییدشده را به‌روز کنید.

برای کنترل پدهای ماژول با فایل مرجع Seeed، [دستور بررسی Plus](plus.md) را اجرا کنید. بسته‌های قابل ارسال و پیش‌نیازها در [راهنمای ساخت](../fab/README.md) آمده‌اند.

## منابع

- [Seeed: XIAO nRF52840 family, pinout and resources](https://wiki.seeedstudio.com/XIAO_BLE/) — تطبیق سیگنال‌ها و مشخصات ماژول؛ فایل کتابخانهٔ تازه قابل دریافت نبود.
- [Vishay 1N4148W، SOD-123](https://www.vishay.com/docs/86356/1n4148w.pdf) — انتخاب قطعهٔ دیود.
- [OLED انتخابی ECA](https://eshop.eca.ir/ماژول-های-نمایشگر-HMI/7219-ماژول-نمایشگر-oled-تک-رنگ-091-اینچ-دارای-ارتباط-i2c-و-چیپ-درایور-ssd1306.html) — مشخصات و تصاویر در مرورگر بررسی شدند؛ متن pull-up مبهم است.
- [باتری انتخابی ECA](https://eshop.eca.ir/باتری-لیتیوم-پلیمر/25911-باتری-لیتیوم-پلیمر-37v-ظرفیت-900mah-کد-603030.html) — ابعاد، ظرفیت و ذکر نیاز به محافظ.
- [استبلایزر اعلام‌شده](https://www.amazon.ae/dp/B0C61X6DNX) — صفحهٔ اصلی قابل بازیابی نبود؛ plate-mount بودن بر مبنای تأیید شما است.
