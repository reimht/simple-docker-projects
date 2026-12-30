"""Einfache Spiellogik, auch ohne PyBadge ausführbar."""

WIDTH, HEIGHT, SIZE, STEP = 160, 128, 12, 8
LEFT, UP, DOWN, RIGHT = 7, 6, 5, 4


def move(x, y, button):
    if button == LEFT:
        x -= STEP
    elif button == RIGHT:
        x += STEP
    elif button == UP:
        y -= STEP
    elif button == DOWN:
        y += STEP
    return max(0, min(WIDTH - SIZE, x)), max(0, min(HEIGHT - SIZE, y))
