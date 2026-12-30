"""PyBadge LC: Mit dem Steuerkreuz ein farbiges Quadrat bewegen."""
import time
import board
import displayio
import keypad
from game import move, SIZE

screen = board.DISPLAY
background = displayio.Bitmap(screen.width, screen.height, 1)
background_palette = displayio.Palette(1)
background_palette[0] = 0x182444
square = displayio.Bitmap(SIZE, SIZE, 1)
square_palette = displayio.Palette(1)
square_palette[0] = 0xFFCC00
sprite = displayio.TileGrid(square, pixel_shader=square_palette, x=72, y=56)
scene = displayio.Group()
scene.append(displayio.TileGrid(background, pixel_shader=background_palette))
scene.append(sprite)
screen.root_group = scene
keys = keypad.ShiftRegisterKeys(
    clock=board.BUTTON_CLOCK, data=board.BUTTON_OUT, latch=board.BUTTON_LATCH,
    key_count=8, value_when_pressed=True, interval=0.1,
)
while True:
    event = keys.events.get()
    if event and event.pressed:
        sprite.x, sprite.y = move(sprite.x, sprite.y, event.key_number)
    time.sleep(0.01)
