"""Render the FOSSBot panels independently of ROS and the window manager."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw, ImageFont

BG = '#0c1421'
PANEL = '#172437'
LINE = '#30425a'
WHITE = '#f2f6ff'
MUTED = '#afc1d9'
MINT = '#56e4bd'
BLUE = '#8cbcff'
RED = '#ff8884'
CONTROL_SIZE = (360, 460)
STOP_TOP, STOP_BOTTOM = 190, 270
MAP_SIZE = 400
SCALE = 20  # pixels per metre


@lru_cache(maxsize=32)
def font(size, bold):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + name, size)


def label(draw, xy, text, size, color=WHITE, bold=False, anchor='lm'):
    draw.text(xy, text, font=font(size, bold), fill=color, anchor=anchor)


def velocity_at(y):
    """Use the same boundaries for hit testing and rendering the stop band."""
    if y < STOP_TOP:
        return 0.2
    if y >= STOP_BOTTOM:
        return -0.2
    return 0.0


@lru_cache(maxsize=3)
def controls(speed):
    image = Image.new('RGB', CONTROL_SIZE, BG)
    draw = ImageDraw.Draw(image)
    for direction, top, caption, color in (
        (1, 0, 'Do przodu', MINT), (-1, STOP_BOTTOM, 'Do tyłu', BLUE)
    ):
        active = direction * speed > 0
        ink = BG if active else color
        draw.rounded_rectangle((12, top + 10, 348, top + 179), 18,
                               fill=color if active else PANEL, outline=color, width=2)
        y = top + 51
        draw.line([(180, y + 20*direction), (180, y - 20*direction)], ink, 6)
        draw.line([(159, y), (180, y - 21*direction), (201, y)], ink, 6, joint='curve')
        label(draw, (180, top + 103), caption, 26, BG if active else WHITE, True, 'mm')
        label(draw, (180, top + 141), '+0,20 m/s' if direction == 1 else '−0,20 m/s',
              16, ink, True, 'mm')
    ink = BG if speed == 0 else RED
    draw.rounded_rectangle((12, STOP_TOP, 348, STOP_BOTTOM-1), 16,
                           fill=RED if speed == 0 else '#321f2a', outline=RED, width=2)
    draw.rounded_rectangle((58, 220, 78, 240), 3, fill=ink)
    label(draw, (93, 230), 'STOP', 24, ink, True)
    draw.rounded_rectangle((207, 214, 307, 246), 7, outline=ink)
    label(draw, (257, 230), 'SPACJA', 14, ink, True, 'mm')
    return image


def number(value):
    return f'{value if abs(value) >= 0.005 else 0:.2f}'.replace('.', ',')


def dashboard(x, y, speed, history, scan, marker, yaw, live, lidar_status=None):
    image = Image.new('RGB', (820, 520), BG)
    draw = ImageDraw.Draw(image)
    label(draw, (22, 32), 'FOSSBot', 22, WHITE, True)
    draw.line((148, 18, 148, 46), LINE, 2)
    if lidar_status:
        label(draw, (168, 32), lidar_status.replace('.', ','), 16, BLUE, True)
    else:
        label(draw, (168, 32), 'Brak świeżych danych LiDAR', 16, MUTED)
    status = 'Odometria aktywna' if live else 'Brak świeżej odometrii'
    color = MINT if live else RED
    draw.ellipse((567, 27, 577, 37), fill=color)
    label(draw, (588, 32), status, 15, color, True)

    draw.rounded_rectangle((18, 66, 371, 198), 16, fill=PANEL)
    label(draw, (38, 92), 'Prędkość liniowa', 16, MUTED)
    color = MINT if speed >= 0 else BLUE
    label(draw, (36, 149), number(speed) if live else '—', 50, color, True)
    label(draw, (224, 155), 'm/s', 20, MUTED)
    for left, axis, val in ((18, 'X', x), (199, 'Y', y)):
        draw.rounded_rectangle((left, 210, left+172, 300), 14, fill=PANEL)
        label(draw, (left+16, 233), 'Pozycja ' + axis, 14, MUTED)
        value = number(val) + ' m' if yaw is not None else '—'
        label(draw, (left+16, 269), value, 21 if len(value) < 10 else 17, WHITE, True)

    draw.rounded_rectangle((18, 312, 371, 502), 16, fill=PANEL)
    label(draw, (36, 338), 'Prędkość  /  m/s', 15, WHITE, True)
    label(draw, (350, 338), '5 s', 14, MUTED, anchor='rm')
    for row, text in ((375, '+0,2'), (415, '0'), (455, '−0,2')):
        label(draw, (74, row), text, 13, MUTED, anchor='rm')
        draw.line((86, row, 350, row), LINE if row != 415 else '#637994')
    points = []
    for i, v in enumerate(reversed(history)):
        if v is not None:
            points.append((350 - i*264/99, 415 - max(-0.25, min(0.25, v))*200))
        else:
            if len(points) > 1:
                draw.line(points, MINT, 3)
            points = []
    if len(points) > 1:
        draw.line(points, MINT, 3)
    label(draw, (86, 480), '−5 s', 12, MUTED)
    label(draw, (350, 480), 'teraz', 12, MUTED, anchor='rm')

    draw.rounded_rectangle((384, 66, 802, 502), 16, fill=PANEL)
    label(draw, (401, 90), 'Mapa LiDAR', 16, WHITE, True)
    label(draw, (781, 90), 'Siatka  1 m', 14, MUTED, anchor='rm')
    # The source raster spans 20 m. Leave a margin for the map legend.
    size = 360
    tile = Image.new('RGB', (size, size), '#101c2c')
    grid = ImageDraw.Draw(tile)
    for i in range(0, size, size//20):
        ink = '#30465c' if i % 90 == 0 else '#1c3045'
        grid.line((0, i, size, i), ink)
        grid.line((i, 0, i, size), ink)
    tile.paste(BLUE, (0, 0, size, size), Image.fromarray(scan[:, :, 0]).resize(tile.size))
    if yaw is not None:
        cx, cy = (p * size / MAP_SIZE for p in marker)
        grid.ellipse((cx-11, cy-11, cx+11, cy+11), fill=BG, outline=MINT, width=2)
        arrow = [(cx + r*math.cos(yaw+a), cy - r*math.sin(yaw+a))
                 for r, a in ((9, 0), (7, 2.45), (4, math.pi), (7, -2.45))]
        grid.polygon(arrow, fill=MINT)
    image.paste(tile, (413, 110))
    label(draw, (414, 485), '▲  Robot', 13, MINT, True)
    label(draw, (774, 485), '●  Pomiary LiDAR', 13, BLUE, True, 'rm')
    return image
