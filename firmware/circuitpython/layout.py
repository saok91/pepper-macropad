"""PCB net mapping; HID usage values are standard keyboard/keypad page 0x07."""
ROW_D = (6, 3, 2, 1, 0)  # R1..R5
COL_D = (10, 9, 8, 7)    # C1..C4
# Matrix slots, including the three unpopulated positions.
KEYMAP = (83, 84, 85, 86, 95, 96, 97, None, 92, 93, 94, 87,
          89, 90, 91, None, 98, None, 99, 88)
SWITCHES = (1, 2, 3, 4, 5, 6, 7, None, 8, 9, 10, 11,
            12, 13, 14, None, 15, None, 16, 17)

def report_keys(held):
    # Standard HID is six-key rollover. Excess keys become visible as earlier keys lift.
    return tuple(sorted({KEYMAP[k] for k in held if 0 <= k < 20 and KEYMAP[k] is not None}))[:6]

class Reporter:
    """Keep held state across reports; release old transport on USB/BLE handover."""
    def __init__(self):
        self.target = None
        self.sent = set()

    def update(self, target, held):
        wanted = set(report_keys(held))
        if target is not self.target:
            if self.target is not None:
                try:
                    self.target.release_all()
                except (OSError, RuntimeError):
                    pass  # Old host may already be physically disconnected.
            self.target = target
            self.sent = set()
            if target is not None:
                target.release_all()  # Clear reports retained across a previous connection.
        if target is None:
            return
        released = self.sent - wanted
        pressed = wanted - self.sent
        if released:
            target.release(*released)
        if pressed:
            target.press(*pressed)
        self.sent = wanted

    def invalidate(self):
        # Force synchronization on next connection / transient transport failure.
        self.target = None
        self.sent = set()
