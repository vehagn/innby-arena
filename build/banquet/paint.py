"""Paints the banquet's own textures: the party. With the standard library alone, and the same
every time, so nothing but this is in the repository. What isn't here is OpenArena's."""
import math
import random
import struct
import zlib
from math import atan2, cos, hypot, pi, sin


def png(width, height, pixel, alpha=False):
    """A picture as a PNG: `pixel(x, y)` gives each colour, from 0 to 255 and beyond."""
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            rows.extend(min(255, max(0, int(part))) for part in pixel(x, y))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    header = struct.pack(">IIBBBBB", width, height, 8, 6 if alpha else 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")


def mix(a, b, t):
    t = min(1, max(0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def times(colour, k):
    return tuple(part * k for part in colour)


def noise(seed, size, cells):
    """Smooth noise from 0 to 1, which goes on past the edge where it began."""
    rng = random.Random(seed)
    grid = [[rng.random() for _ in range(cells)] for _ in range(cells)]
    ease = lambda t: t * t * (3 - 2 * t)

    def at(x, y):
        u, v = x * cells / size, y * cells / size
        i, j = int(u) % cells, int(v) % cells
        s, t = ease(u % 1), ease(v % 1)
        k, l = (i + 1) % cells, (j + 1) % cells
        return (grid[j][i] * (1 - s) + grid[j][k] * s) * (1 - t) + (grid[l][i] * (1 - s) + grid[l][k] * s) * t
    return at


def scattered(seed, count, long, wide, colours, ground, upright=0):
    """Leaves, or blades of grass, one on top of another: `long` and `wide`, at any angle unless
    they're `upright`."""
    rng = random.Random(seed)
    canvas = [[ground] * 256 for _ in range(256)]
    for i in range(count):
        x, y = rng.uniform(0, 256), rng.uniform(0, 256)
        angle = rng.gauss(-pi / 2, 0.35) if upright else rng.uniform(0, 2 * pi)
        # Those on top catch more of the light.
        colour = times(rng.choice(colours), 0.45 + 0.55 * i / count + rng.uniform(-0.08, 0.08))
        reach = int(long) + 1
        for v in range(int(y) - reach, int(y) + reach + 1):
            for u in range(int(x) - reach, int(x) + reach + 1):
                along = (u - x) * cos(angle) + (v - y) * sin(angle)
                across = abs((v - y) * cos(angle) - (u - x) * sin(angle))
                if abs(along) < long and across < wide * cos(along / long * pi / 2):
                    canvas[v % 256][u % 256] = times(colour, 0.8 if across < wide * 0.18 else 1)
    return png(256, 256, lambda x, y: canvas[y][x])


def segment(x, y, ax, ay, bx, by):
    """How far a point is from a line between two others."""
    dx, dy = bx - ax, by - ay
    t = min(1, max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return hypot(x - ax - t * dx, y - ay - t * dy)


def wallpaper(ground, figure, gold):
    fine = noise(1, 256, 64)

    def pixel(x, y):
        colour = times(ground, 0.93 + 0.14 * fine(x, y))
        # A flower in every other square, and a small one between.
        for (cx, cy, size) in ((64, 64, 1), (192, 192, 1), (192, 64, 0.38), (64, 192, 0.38)):
            for ox in (-256, 0, 256):
                for oy in (-256, 0, 256):
                    dx, dy = (x - cx - ox) / size, (y - cy - oy) / size
                    r = hypot(dx * 1.25, dy)
                    if r > 64:
                        continue
                    a = atan2(dx, -dy)
                    petals = 34 + 20 * cos(4 * a) + 7 * cos(8 * a)
                    if r < 7:
                        colour = gold
                    elif abs(r - petals) < 1.8 / size ** 0.5:
                        colour = mix(figure, gold, 0.6)
                    elif r < petals:
                        colour = times(figure, 0.9 + 0.2 * (r / 60))
        return colour
    return png(256, 256, pixel)


def plaster(ground, seed):
    big, small = noise(seed, 256, 8), noise(seed + 1, 256, 90)
    return png(256, 256, lambda x, y: times(ground, 0.86 + 0.14 * big(x, y) + 0.1 * small(x, y)))


def cloth():
    """A tablecloth from its edge at the top to its hem."""
    def pixel(x, y):
        fold = 0.5 + 0.5 * sin(2 * pi * x / 32 + 0.8 * sin(2 * pi * x / 128))
        colour = times((238, 232, 222), 1 - 0.32 * fold * min(1, y / 50))
        hem = 116 + 6 * abs(sin(pi * x / 16))
        if 96 < y < 101 or 105 < y < 107:
            colour = mix(colour, (190, 140, 50), 0.8)
        return colour if y < hem else times(colour, 0.5)
    return png(128, 128, pixel)


def linen():
    weave = noise(4, 128, 64)
    return png(128, 128, lambda x, y: times((240, 235, 226), 0.9 + 0.1 * weave(x, y)))


def icing(drips):
    rng = random.Random(5)
    colours = [(240, 80, 110), (70, 160, 230), (250, 200, 60), (90, 200, 120), (170, 90, 210)]
    sprinkles = [(rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(0, pi), rng.choice(colours)) for _ in range(90)]
    soft = noise(6, 256, 16)

    def top(x, y):
        for sx, sy, a, colour in sprinkles:
            for ox in (-256, 0, 256):
                for oy in (-256, 0, 256):
                    if abs(x - sx - ox) < 8 and abs(y - sy - oy) < 8:
                        u, v = 5 * cos(a), 5 * sin(a)
                        if segment(x, y, sx + ox - u, sy + oy - v, sx + ox + u, sy + oy + v) < 1.8:
                            return colour
        return times((255, 188, 205), 0.92 + 0.08 * soft(x, y))

    def side(x, y):
        # It runs down over the sponge, further in some places than in others.
        edge = 34 + 16 * sin(2 * pi * x / 64) + 10 * sin(2 * pi * x * 3 / 256 + 1) + 8 * sin(2 * pi * x * 7 / 256)
        if y < edge:
            return times((255, 180, 200), 1.02 - 0.18 * max(0, 1 - (edge - y) / 8))
        if y > 112:
            return times((255, 246, 236), 0.75 + 0.25 * abs(sin(pi * x / 16)))
        if 70 < y < 80:
            return times((206, 60, 84), 0.9 + 0.2 * soft(x, y))
        return times((240, 206, 142), 0.8 + 0.25 * soft(x * 3 % 256, y * 3))
    return png(256, 128, side) if drips else png(256, 256, top)


def present(paper, figure, ribbon, pattern):
    """The side of a present, all of it, with the ribbon across."""
    def pixel(x, y):
        dx, dy = abs(x - 63.5), abs(y - 63.5)
        if min(dx, dy) < 9:
            across = min(dx, dy)
            return times(ribbon, 1.08 - 0.06 * across if across < 8 else 0.45)
        if pattern == "dots":
            on = hypot((x + 8) % 32 - 16, (y + 8) % 32 - 16) < 7
        elif pattern == "stripes":
            on = (x + y) % 32 < 14
        elif pattern == "stars":
            u, v = (x + 8) % 32 - 16, (y + 8) % 32 - 16
            on = hypot(u, v) < 6.5 + 4 * cos(5 * atan2(u, -v))
        else:
            on = (x // 16 + y // 16) % 2
        edge = 0.72 + 0.28 * min(1, min(x, y, 127 - x, 127 - y) / 5)
        return times(figure if on else paper, edge)
    return png(128, 128, pixel)


def tiles(size, colours, grout, bond=False):
    marble = noise(9, 256, 12)
    wide = size * 2 if bond else size

    def pixel(x, y):
        row = y // size
        u = (x + (row % 2) * wide // 2) if bond else x
        column = u // wide
        inside = min(u % wide, wide - 1 - u % wide, y % size, size - 1 - y % size)
        if inside < 1.5:
            return grout
        colour = colours[(column + row) % len(colours)]
        return times(colour, (0.86 + 0.2 * marble(x, y)) * (1.08 if inside < 4 else 1))
    return png(256, 256, pixel)


def dance(colour):
    """A lit glass tile of the dance floor."""
    def pixel(x, y):
        inside = min(x, y, 127 - x, 127 - y)
        if inside < 4:
            return (30, 30, 34)
        middle = 1 - hypot(x - 63.5, y - 63.5) / 95
        grid = 0.85 if (x % 16 < 1 or y % 16 < 1) else 1
        return times(mix(colour, (255, 255, 255), 0.35 * middle), (0.45 + 0.6 * middle) * grid * (0.6 if inside < 7 else 1))
    return png(128, 128, pixel)


def bunting():
    colours = [(226, 62, 72), (250, 196, 50), (60, 150, 220), (80, 186, 110)]

    def pixel(x, y):
        if y < 5:
            return (236, 230, 214, 255)
        u, flag = x % 64 - 31.5, x // 64
        if abs(u) < 27 * (1 - (y - 4) / 56):
            return (*times(colours[flag], 0.85 + 0.15 * cos(u / 9)), 255)
        return (*colours[flag], 0)
    return png(256, 64, pixel, alpha=True)


def bulbs(glow):
    def pixel(x, y):
        u = x % 64 - 31.5
        r = hypot(u, y - 26)
        if glow:
            k = max(0, 1 - r / 26) ** 2
            return times((255, 190, 90), k + (1 if r < 6 else 0))
        if r < 6:
            return (255, 226, 160, 255)
        if y < 3 or (abs(u) < 2.5 and y < 22):
            return (24, 26, 24, 255)
        return (24, 26, 24, 0)
    return png(64, 64, pixel, alpha=not glow)


def stars():
    rng = random.Random(12)
    dots = {}
    for _ in range(420):
        x, y, light = rng.randrange(512), rng.randrange(512), rng.random() ** 3
        tint = rng.choice([(255, 255, 255), (200, 215, 255), (255, 236, 205)])
        dots[x, y] = times(tint, 0.25 + 0.75 * light)
        if light > 0.6:
            for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                dots[near[0] % 512, near[1] % 512] = times(tint, 0.35 * light)
    haze, wisps = noise(13, 512, 4), noise(14, 512, 16)
    night = lambda x, y: mix((9, 13, 34), (30, 34, 72), haze(x, y) * 0.8 + wisps(x, y) * 0.25)
    return png(512, 512, lambda x, y: tuple(map(sum, zip(night(x, y), dots.get((x, y), (0, 0, 0))))))


def dots():
    """What the mirror ball throws on the walls."""
    rng = random.Random(15)
    spots = [(32 + 64 * i + rng.uniform(-14, 14), 32 + 64 * j + rng.uniform(-14, 14),
              rng.choice([(255, 255, 255), (255, 130, 190), (130, 210, 255), (255, 214, 130)]))
             for i in range(4) for j in range(4)]

    def pixel(x, y):
        light = (0, 0, 0)
        for sx, sy, colour in spots:
            k = max(0, 1 - hypot(x - sx, y - sy) / 11)
            if k:
                light = times(colour, min(1, k * 1.6))
        return light
    return png(256, 256, pixel)


def mirrors():
    rng = random.Random(16)
    light = [[rng.uniform(0.35, 1) for _ in range(16)] for _ in range(16)]

    def pixel(x, y):
        if x % 8 == 0 or y % 8 == 0:
            return (40, 42, 50)
        return times((205, 212, 230), light[y // 8][x // 8])
    return png(128, 128, pixel)


def shine():
    """A window and a lamp, mirrored in what's round and glossy."""
    def pixel(x, y):
        lamp = max(0, 1 - hypot(x - 40, y - 36) / 17)
        rim = max(0, hypot(x - 63.5, y - 63.5) / 64 - 0.72)
        return times((255, 255, 255), min(1, 1.5 * lamp) * 0.85 + rim * 0.5)
    return png(128, 128, pixel)


def flame():
    def pixel(x, y):
        up = (63 - y) / 63
        wide = 9 * sin(pi * min(1, up * 1.05) ** 0.6) if up < 0.95 else 0
        k = max(0, 1 - abs(x - 15.5) / wide) if wide > 0.5 else 0
        halo = max(0, 1 - hypot((x - 15.5) / 16, (y - 40) / 24)) ** 2
        return tuple(map(sum, zip(times((255, 170, 60), k * 1.4), times((90, 40, 10), halo))))
    return png(32, 64, pixel)


def staves():
    """A barrel's side: its staves upright, and the hoops around it."""
    grain = noise(18, 256, 64)

    def pixel(x, y):
        hoop = min(abs(y - at) for at in (14, 62, 194, 242))
        if hoop < 8:
            return times((86, 84, 88), 1.05 - 0.05 * hoop + 0.25 * grain(x, y))
        stave = x % 32
        shade = 0.55 if stave < 2 else 0.85 + 0.25 * grain(x, y // 6) + 0.1 * ((x // 32) * 7 % 3)
        return times((116, 72, 38), shade * (0.7 if hoop < 11 else 1))
    return png(256, 256, pixel)


def lid():
    """A barrel's end, with its tap hole."""
    grain = noise(19, 128, 64)

    def pixel(x, y):
        r = hypot(x - 63.5, y - 63.5)
        if r > 56:
            return times((86, 84, 88), 0.8 + 0.3 * grain(x, y))
        if hypot(x - 63.5, y - 96) < 5:
            return (30, 18, 10)
        return times((128, 82, 44), (0.5 if x % 22 < 1.5 else 0.8 + 0.3 * grain(x, y // 6)) * (0.6 if r > 52 else 1))
    return png(128, 128, pixel)


def bottles():
    """A shelf of them, lit from behind."""
    rng = random.Random(20)
    colours = [(40, 120, 60), (150, 70, 26), (190, 160, 70), (60, 90, 160), (150, 36, 44), (190, 200, 200)]
    row = [(rng.uniform(0.75, 1), rng.uniform(7, 11), rng.choice(colours), rng.random() < 0.7) for _ in range(10)]

    def pixel(x, y):
        if y > 118:
            return times((92, 56, 30), 1.1 - (y - 118) / 20)
        tall, wide, colour, label = row[min(9, int(x // 25.6))]
        u, up = x % 25.6 - 12.8, (118 - y) / (108 * tall)
        half = wide if up < 0.58 else wide - (wide - 3) * min(1, (up - 0.58) / 0.14)
        if up > 1 or abs(u) > half:
            return times((255, 196, 110), 0.28 + 0.3 * (1 - y / 128))
        if up > 0.92:
            return (170, 140, 70)
        if label and 0.16 < up < 0.44:
            return times((232, 222, 196), 1 - 0.3 * abs(u) / half)
        return tuple(map(sum, zip(times(colour, 1.15 - 0.7 * abs(u) / half), times((120, 120, 110), abs(u + half * 0.5) < 1.2))))
    return png(256, 128, pixel)


def pad(glow):
    """What throws a guest up: a star with rings around it."""
    def pixel(x, y):
        u, v = x - 63.5, y - 63.5
        r, a = hypot(u, v), atan2(u, -v)
        star = r < 20 + 11 * cos(5 * a)
        ring = abs(r - 42) < 3 or abs(r - 52) < 2
        if glow:
            return times((255, 200, 80) if star else (255, 90, 160), 1 if star or ring else max(0, 0.5 - abs(r - 42) / 24))
        if max(abs(u), abs(v)) > 60:
            return (190, 146, 60)
        return (250, 214, 110) if star else (200, 70, 120) if ring else times((74, 26, 52), 1.15 - r / 160)
    return png(128, 128, pixel)


def window(light, dark, frame):
    def pixel(x, y):
        # Its top is round.
        top = 60 - (max(0, 60 * 60 - (x - 63.5) ** 2)) ** 0.5
        inside = min(x, 127 - x, 255 - y, y - top)
        if inside < 7 or abs(x - 63.5) < 3 or (y > 60 and (y - 60) % 64 < 5):
            return times(frame, 1.1 - 0.25 * (inside < 2) - 0.2 * (abs(x - 65) < 1))
        return mix(light, dark, y / 255 + 0.1 * sin(x / 9 + y / 23))
    return png(128, 256, pixel)


def carpet():
    pile = noise(23, 128, 64)

    def pixel(x, y):
        edge = min(x, 127 - x)
        if 6 < edge < 11 or 14 < edge < 16:
            return times((196, 150, 62), 0.8 + 0.3 * pile(x, y))
        diamond = edge > 22 and abs((x - 63.5) % 32 - 16) + abs(y % 32 - 16) < 5
        return times((170, 52, 50) if diamond else (134, 24, 34), 0.75 + 0.4 * pile(x, y))
    return png(128, 128, pixel)


def banner():
    """SKÅL, with a pennant's cut at each end."""
    lines = {
        "S": [(28, 6, 18, 0), (18, 0, 6, 2), (6, 2, 2, 12), (2, 12, 8, 21), (8, 21, 22, 28),
              (22, 28, 28, 38), (28, 38, 22, 48), (22, 48, 10, 50), (10, 50, 1, 44)],
        "K": [(3, 0, 3, 50), (28, 0, 4, 28), (12, 20, 30, 50)],
        "Å": [(0, 50, 15, 2), (15, 2, 30, 50), (6, 33, 24, 33),
              (11, -9, 15, -13), (15, -13, 19, -9), (19, -9, 15, -5), (15, -5, 11, -9)],
        "L": [(3, 0, 3, 50), (3, 50, 27, 50)],
    }
    strokes = [
        (ax + at, ay + 42, bx + at, by + 42)
        for at, letter in zip((108, 176, 244, 316), "SKÅL") for ax, ay, bx, by in lines[letter]
    ]
    weave = noise(24, 512, 128)

    def pixel(x, y):
        if min(x, 511 - x) < 34 * (1 - abs(y - 63.5) / 63.5) or not 4 <= y < 124:
            return (150, 28, 44, 0)
        near = min(segment(x * 0.9 + 25, y, *stroke) for stroke in strokes) if 60 < x < 452 else 99
        if near < 5.5:
            return (250, 224, 150, 255)
        trim = 8 < y < 12 or 116 < y < 120
        return (*times((214, 170, 80) if trim else (158, 30, 48), 0.85 + 0.2 * weave(x, y)), 255)
    return png(512, 128, pixel, alpha=True)


def brass():
    grain = noise(25, 64, 32)
    return png(64, 64, lambda x, y: times((186, 142, 66), 0.7 + 0.5 * grain(x, y)))


def stripes():
    """An awning's."""
    weave = noise(26, 128, 64)
    return png(128, 128, lambda x, y: times((236, 228, 212) if x % 64 < 32 else (190, 44, 54), 0.85 + 0.2 * weave(x, y)))


def ripples():
    one, two = noise(27, 128, 5), noise(28, 128, 9)
    lit = lambda x, y: max(0, 1 - 7 * abs(one(x, y) * 0.65 + two(x, y) * 0.35 - 0.5)) ** 2
    return png(128, 128, lambda x, y: times((120, 200, 235), lit(x, y)))


TEXTURES = {
    "brass": brass,
    "stripes": stripes,
    "ripples": ripples,
    "wallpaper": lambda: wallpaper((104, 26, 40), (128, 40, 52), (196, 150, 70)),
    "wallpaper2": lambda: wallpaper((28, 78, 76), (40, 98, 92), (196, 160, 84)),
    "plaster": lambda: plaster((222, 206, 178), 2),
    "facade": lambda: plaster((186, 120, 74), 7),
    "hedge": lambda: scattered(30, 4200, 7, 3.4, [(70, 122, 52), (84, 138, 58), (58, 106, 50), (104, 150, 66)], (14, 26, 12)),
    "lawn": lambda: scattered(31, 9000, 6, 1.1, [(74, 124, 48), (92, 140, 56), (62, 108, 44), (118, 150, 70)], (30, 48, 22), upright=1),
    "cloth": cloth,
    "linen": linen,
    "icing": lambda: icing(False),
    "cake": lambda: icing(True),
    "present1": lambda: present((196, 40, 52), (240, 236, 226), (244, 200, 80), "dots"),
    "present2": lambda: present((44, 110, 190), (120, 180, 236), (244, 244, 240), "stripes"),
    "present3": lambda: present((48, 140, 84), (246, 214, 96), (206, 44, 60), "stars"),
    "present4": lambda: present((226, 170, 60), (246, 206, 110), (120, 50, 150), "squares"),
    "checks": lambda: tiles(64, [(214, 208, 198), (42, 42, 48)], (90, 88, 84)),
    "kitchen": lambda: tiles(32, [(206, 220, 216), (196, 212, 208), (212, 224, 222)], (130, 138, 134), bond=True),
    "dance1": lambda: dance((236, 60, 150)),
    "dance2": lambda: dance((50, 180, 236)),
    "dance3": lambda: dance((250, 180, 50)),
    "dance4": lambda: dance((150, 80, 236)),
    "bunting": bunting,
    "bulbs": lambda: bulbs(False),
    "bulbs_glow": lambda: bulbs(True),
    "stars": stars,
    "dots": dots,
    "mirrors": mirrors,
    "shine": shine,
    "flame": flame,
    "staves": staves,
    "lid": lid,
    "bottles": bottles,
    "pad": lambda: pad(False),
    "pad_glow": lambda: pad(True),
    "window_in": lambda: window((40, 52, 104), (18, 24, 56), (120, 78, 44)),
    "window_out": lambda: window((255, 214, 130), (236, 160, 70), (96, 60, 34)),
    "carpet": carpet,
    "banner": banner,
}
