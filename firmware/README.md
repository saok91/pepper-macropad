# firmware آزمایشی Pepper

کد `circuitpython/code.py` و `layout.py` برای راه‌اندازی ۱۷ کلید، USB HID، BLE HID و نمایشگر اختیاری SSD1306 با ابعاد 128×32 آماده شده‌اند. این نسخه یک نام‌پد پایه برای آزمون سخت‌افزار است؛ ماکروهای دلخواه و مصرف کمِ محصول نهایی هنوز تعریف نشده‌اند. روی سخت‌افزار واقعی اجرا/فلش نشده است.

## نصب و محدودیت سازگاری

مبنای API این کد CircuitPython 10.x است. [راهنمای Seeed](https://wiki.seeedstudio.com/XIAO-BLE_CircutPython/) و [صفحهٔ رسمی build خانوادهٔ nRF52840 Sense](https://circuitpython.org/board/Seeed_XIAO_nRF52840_Sense/) را مبنا قرار دهید. نگاشت یازده GPIO مشترک با Plus با [منبع رسمی pins.c](https://github.com/adafruit/circuitpython/blob/main/ports/nordic/boards/Seeed_XIAO_nRF52840_Sense/pins.c) و نت‌لیست این برد تطبیق داده شده؛ اما بوت و نصب همین build روی **ماژول Plus شما** عملاً آزموده نشده است. پیش از کپی UF2، شناسهٔ برد در `INFO_UF2.TXT` و دستورالعمل فعلی Seeed برای Plus را تطبیق دهید؛ build نامرتبط یا عملیات پاک‌کردن SWD انجام ندهید. این مخزن UF2 تأییدشده برای Plus تحویل نمی‌دهد.

پس از نصب نسخهٔ سازگار، از [بستهٔ کتابخانهٔ رسمی Adafruit](https://circuitpython.org/libraries) مخصوص همان نسخهٔ اصلی CircuitPython، موارد زیر را در `CIRCUITPY/lib` کپی کنید:

- پوشه‌های `adafruit_hid`، `adafruit_ble` و `adafruit_bus_device`.
- فایل‌های `adafruit_ssd1306.mpy` و `adafruit_framebuf.mpy` و وابستگی‌های اعلام‌شدهٔ بسته.
- دو فایل `code.py` و `layout.py` این مخزن را در ریشهٔ CIRCUITPY قرار دهید. نسخهٔ قبلی کد دستگاه را ابتدا نگه دارید.

## رفتار

- ماتریس ۵×۴ با ۱۷ خانهٔ پر؛ جهت COL2ROW، ستون‌ها به آند دیود. نگاشت فیزیکی با `review/final/netlist.xml` آزموده می‌شود.
- چیدمان نام‌پد: ردیف بالا NumLock، /، *، -؛ سپس 7/8/9، 4/5/6 و + عمودی، 1/2/3، و 0/./Enter. رفتار اعداد به NumLock سیستم‌عامل وابسته است. `layout.py` محل تغییر HID usageهاست.
- USB اولویت دارد؛ اتصال USB نباید کلید فشردهٔ قبلی را در BLE نگه دارد. راه‌اندازی بدون کابل USB منتظر enumeration نمی‌ماند.
- نام BLE برابر `Pepper`؛ پنجرهٔ تبلیغ اتصال ۱۸۰ ثانیه پس از روشن‌شدن با باتری و پس از جداشدن USB. برای بازکردن مجدد پنجره، دستگاه را ریست/خاموش‌روشن کنید. اتصال و رفتار bonding باید روی میزبان واقعی آزمایش شود.
- حداکثر شش کلید هم‌زمان در HID؛ با رهاشدن کلیدهای قبلی، کلیدهای اضافهٔ نگه‌داشته‌شده وارد گزارش می‌شوند. NKRO نیست.
- I2C با 100kHz؛ آدرس 0x3C یا 0x3D خودکار پیدا می‌شود. نبود نمایشگر مانع کار کیبورد نمی‌شود. صفحه شبکهٔ وضعیت ۵×۴ کلید و نشانگر اتصال است؛ نوار بالا USB و پایین BLE. OLED پس از ۳۰ ثانیه بی‌کاری خاموش می‌شود؛ این به معنی خواب عمیق کل دستگاه نیست.
- کد جریان شارژ را تغییر نمی‌دهد، مصرف باتری بهینه نشده و محافظ تخلیهٔ بیش‌ازحد نرم‌افزاری ندارد؛ سلول باید محافظ سخت‌افزاری داشته باشد.

## آزمایش

روی کامپیوتر: `python -m unittest discover -s firmware -p "test_*.py" -v` و `python -m py_compile firmware/circuitpython/code.py firmware/circuitpython/layout.py`.

این آزمون‌ها وضعیت کلید، رهاشدن، تغییر USB/BLE، محدودیت شش کلید و نگاشت نت‌لیست را کنترل می‌کنند؛ شبیه‌ساز CircuitPython یا اثبات عملکرد BLE نیستند. ابتدا `DIAGNOSTIC_ONLY = True` بگذارید و در کنسول سریال فشردن/رهاکردن SW1 تا SW17 را ببینید. سپس در یک ویرایشگر خالی با `False` تست کنید: هر کلید، نگه‌داشتن طولانی، شش کلید، رهاکردن، وصل/قطع USB هنگام نگه‌داشتن کلید، بوت فقط با باتری، اتصال BLE، خواب OLED و روشن‌شدن مجدد. با قطع نمایشگر نیز کیبورد باید کار کند.

منابع API: [keypad](https://docs.circuitpython.org/en/stable/shared-bindings/keypad/index.html)، [Adafruit HID](https://docs.circuitpython.org/projects/hid/en/stable/api.html)، [BLE HID](https://docs.circuitpython.org/projects/ble/en/latest/standard_services.html)، [SSD1306](https://docs.circuitpython.org/projects/ssd1306/en/latest/index.html).
