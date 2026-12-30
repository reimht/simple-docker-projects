# PyBadge LC development

Target: Adafruit PyBadge LC, ATSAMD51, 160x128 display, D-pad and A/B/Start/Select buttons. Prefer CircuitPython 9 or later for this example. The example uses only built-in CircuitPython modules, including board.DISPLAY, displayio and keypad.ShiftRegisterKeys. Buttons use a shift register with board.BUTTON_CLOCK, BUTTON_OUT and BUTTON_LATCH; do not assume board.BUTTON_A is a direct pin. Key numbers are B=0, A=1, Start=2, Select=3, Right=4, Down=5, Up=6, Left=7. LC lacks the regular PyBadge accelerometer and five NeoPixels. Do not assume those are present.

Copy example/*.py into a project under /projects before editing. The device must already run CircuitPython; copy game.py and code.py to its mounted CIRCUITPY drive only after confirming the path and backing up existing files. The drive is optional and may be at /pybadge/CIRCUITPY. Do not replace firmware or existing board files without asking. A serial port alone does not identify firmware.

Use pybadge-photo /projects/your-project/display.jpg to capture a connected camera; ask an image-capable model to inspect the JPEG. Camera access is optional and requires a passed-through V4L2 device and permissions. Never assume a camera, board or CIRCUITPY drive is connected. Hardware-free tests cannot prove the screen, buttons, USB or camera work.
