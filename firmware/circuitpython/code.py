"""Pepper prototype: USB/BLE numpad, 17 keys and optional SSD1306 status matrix.
CircuitPython 10.x; hardware validation is required. No runtime battery protection.
"""
import time
import board
import keypad
import busio
import supervisor
import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_ble import BLERadio
from adafruit_ble.services.standard.hid import HIDService
from adafruit_ble.advertising.standard import ProvideServicesAdvertisement
from layout import ROW_D, COL_D, KEYMAP, SWITCHES, Reporter

DIAGNOSTIC_ONLY = False  # True: print key events, do not type into the host.
OLED_IDLE_SECONDS = 30
PAIRING_WINDOW_SECONDS = 180

matrix = keypad.KeyMatrix(
    row_pins=tuple(getattr(board, 'D%d' % n) for n in ROW_D),
    column_pins=tuple(getattr(board, 'D%d' % n) for n in COL_D),
    columns_to_anodes=True, interval=0.005, debounce_threshold=2, max_events=64,
)
# Keyboard's default USB timeout waits forever; battery-only boot must not wait.
usb_keyboard = None
usb_retry_at = 0
ble = BLERadio()
ble.name = 'Pepper'
hid = HIDService()
ble_keyboard = Keyboard(hid.devices)
advertisement = ProvideServicesAdvertisement(hid)
advertisement.appearance = 961  # HID keyboard

# OLED failure must not stop keyboard operation. I2C starts at conservative 100 kHz.
display = None
try:
    import adafruit_ssd1306
    i2c = busio.I2C(board.SCL, board.SDA, frequency=100000)
    deadline = time.monotonic() + 1
    while not i2c.try_lock():
        if time.monotonic() > deadline:
            raise RuntimeError('I2C bus busy')
    try:
        addresses = i2c.scan()
    finally:
        i2c.unlock()
    address = next((a for a in (0x3C, 0x3D) if a in addresses), None)
    print('I2C addresses:', [hex(a) for a in addresses])
    if address is not None:
        display = adafruit_ssd1306.SSD1306_I2C(128, 32, i2c, addr=address)
except (ImportError, OSError, RuntimeError) as error:
    print('OLED unavailable:', error)

held = set()
reporter = Reporter()
started = last_activity = time.monotonic()
last_draw = 0
last_status = None
hid_error_at = 0
oled_awake = True
was_usb = bool(supervisor.runtime.usb_connected)
pair_until = started + PAIRING_WINDOW_SECONDS
print('Pepper ready: 17-key numpad; USB has priority; BLE name Pepper')
try:
    while True:
        now = time.monotonic()
        usb_connected = bool(supervisor.runtime.usb_connected)
        if not usb_connected:
            usb_keyboard = None
        elif usb_keyboard is None and now >= usb_retry_at:
            usb_retry_at = now + 1
            try:
                usb_keyboard = Keyboard(usb_hid.devices, timeout=0)
            except (OSError, RuntimeError) as error:
                print('USB enumeration pending:', error)
        if was_usb and not usb_connected:
            pair_until = now + PAIRING_WINDOW_SECONDS
        was_usb = usb_connected
        if not usb_connected and not ble.connected and now < pair_until:
            if not ble.advertising:
                ble.start_advertising(advertisement)
        elif ble.advertising:
            ble.stop_advertising()
        target = usb_keyboard if usb_connected else (ble_keyboard if ble.connected else None)
        if DIAGNOSTIC_ONLY:
            target = None
        status = 'USB' if usb_connected else ('BLE' if ble.connected else 'WAIT')
        if status != last_status:
            print('Transport:', status)
            last_status = status
        event = matrix.events.get()
        while event:
            k = event.key_number
            if KEYMAP[k] is not None:
                if event.pressed:
                    held.add(k)
                else:
                    held.discard(k)
                last_activity = now
                print('SW%d %s' % (SWITCHES[k], 'down' if event.pressed else 'up'))
            event = matrix.events.get()
        if matrix.events.overflowed:
            # Lost release events must never leave a key held indefinitely.
            held.clear()
            matrix.reset()
            matrix.events.clear()
            print('Event overflow: matrix reset')
        try:
            reporter.update(target, held)
        except (OSError, RuntimeError) as error:
            reporter.invalidate()
            if now >= hid_error_at:
                print('HID waiting:', error)
                hid_error_at = now + 1
        if display is not None and now-last_draw >= 0.1:
            last_draw = now
            awake = bool(held) or now-last_activity < OLED_IDLE_SECONDS
            try:
                if awake != oled_awake:
                    display.write_cmd(0xAF if awake else 0xAE)
                    oled_awake = awake
                if awake:
                    display.fill(0)
                    # Five rows x four columns correspond exactly to schematic matrix.
                    for k, code in enumerate(KEYMAP):
                        if code is not None:
                            x, y = (k % 4)*20, (k // 4)*6
                            display.rect(x, y, 17, 5, 1)
                            if k in held:
                                display.fill_rect(x+1, y+1, 15, 3, 1)
                    # Connection indicators: upper bar USB, lower bar BLE.
                    display.rect(90, 3, 30, 8, 1)
                    display.rect(90, 18, 30, 8, 1)
                    if usb_connected:
                        display.fill_rect(92, 5, 26, 4, 1)
                    elif ble.connected:
                        display.fill_rect(92, 20, 26, 4, 1)
                    display.show()
            except OSError as error:
                print('OLED disconnected:', error)
                display = None
        time.sleep(0.001)
finally:
    reporter.update(None, set())
    if ble.advertising:
        ble.stop_advertising()
    matrix.deinit()
