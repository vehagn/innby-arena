"""The Banquet: a map of Arena's own. A hall with a dance floor and a cake, a balcony all the way
round it, a bar, a kitchen, a heap of presents, a cellar below and a garden outside.

    python3 banquet.py {folder}

writes maps/banquet.map there, for q3map2, with the shaders and the textures it needs. North is
the way y goes, and lengths are in the engine's units: a player is 30 wide and 56 tall, steps
up 18 and jumps up about 45. Bots jump up 32 at the most, so nothing they'd want is higher than
that above the step before it."""
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from math import cos, pi, sin
from pathlib import Path

from brushes import Room, Texture, ball, box, carved, entity, hanging, patch, prism, slope
from paint import TEXTURES

OWN = "banquet/"
PARQUET = Texture("gothic_ceiling/woodceiling1a", 0.5)
WOOD = "gothic_trim/wood2"
PANEL = Texture("e7/e7panelwood", 0.5)
BRICK = Texture("e7/e7bricks01", 0.5)
STONE = Texture("e7/e7sbrickfloor", 0.5)
PAVING = Texture("acc_dm5/stntiles_moss2", 0.5)
GRASS, HEDGE = Texture(OWN + "lawn", 0.5), Texture(OWN + "hedge", 0.375)
SKY = OWN + "sky"
WALLPAPER, WALLPAPER2 = Texture(OWN + "wallpaper", 0.5), Texture(OWN + "wallpaper2", 0.5)
PLASTER, FACADE = Texture(OWN + "plaster", 0.75), Texture(OWN + "facade", 0.75)
CHECKS, KITCHEN = Texture(OWN + "checks", 0.5), Texture(OWN + "kitchen", 0.5)
CLIP = "common/clip"

UP = 208      # The balcony's floor, and the rooms' upstairs.
DOWN = -240   # The cellar's.
LAWN = -64    # The garden's, but for the terrace, which is level with the house.

world = []    # Brushes and curves.
things = []   # Everything else.


def add(*brushes):
    world.extend(brushes)


# --- The rooms -------------------------------------------------------------------------------

def papered(x0, y0, x1, y1, bottom, top, paper, floor, ceiling, rail=56):
    """A room with panels up to the rail, and wallpaper from there."""
    return [Room((x0, y0, bottom), (x1, y1, bottom + rail), floor=floor, walls=PANEL),
            Room((x0, y0, bottom + rail), (x1, y1, top), ceiling=ceiling, walls=paper)]


def door(x0, y0, x1, y1, bottom, height, floor=PARQUET):
    return Room((x0, y0, bottom), (x1, y1, bottom + height), floor=floor, ceiling=WOOD, walls=WOOD)


outside = dict(floor=GRASS, ceiling=SKY, walls=SKY)
rooms = [
    # Outside: the garden, up to the house on three sides, and the sky over the roof.
    Room((-1120, -1152, LAWN), (1120, -544, 640), n=FACADE, **outside),
    Room((-1120, -544, LAWN), (-672, -480, 640), n=FACADE, e=FACADE, **outside),
    Room((672, -544, LAWN), (1120, -480, 640), n=FACADE, w=FACADE, **outside),
    Room((-1120, -544, 512), (1120, -256, 640), ceiling=SKY, walls=SKY),
    # The hall, and the rooms to the west and the east of it, down here and upstairs.
    *papered(-640, -512, 640, 640, 0, 448, Texture(OWN + "hallpaper", 0.5), PARQUET, PLASTER),
    *papered(-1120, -448, -672, 192, 0, 400, WALLPAPER2, PARQUET, PLASTER),
    *papered(672, -448, 1120, 192, 0, 176, Texture("gothic_wall/streetbricks14", 0.5), PARQUET, WOOD),
    *papered(672, -448, 1120, 192, UP, 400, WALLPAPER2, PARQUET, PLASTER),
    Room((672, 224, 0), (1120, 640, 176), floor=CHECKS, ceiling=PLASTER, walls=KITCHEN),
    *papered(-1120, 224, -672, 640, 0, 176, WALLPAPER, PARQUET, PLASTER),
    # The cellar, and the stairs down to it from the kitchen and the cloakroom.
    Room((-608, 192, DOWN), (608, 640, -64), floor=STONE, ceiling=BRICK, walls=BRICK),
    Room((-1056, 512, DOWN), (-672, 640, 0), floor=STONE, ceiling=BRICK, walls=BRICK),
    Room((-672, 512, DOWN), (-608, 640, -96), floor=STONE, ceiling=BRICK, walls=BRICK),
    Room((672, 512, DOWN), (1056, 640, 0), floor=STONE, ceiling=BRICK, walls=BRICK),
    Room((608, 512, DOWN), (672, 640, -96), floor=STONE, ceiling=BRICK, walls=BRICK),
    # And the hole behind the big stairs, which the jump pad in the cellar is for.
    Room((-80, 496, -64), (80, 592, 0), floor=STONE, ceiling=WOOD, walls=WOOD),
]
for x, half, height in ((-384, 64, 144), (0, 112, 168), (384, 64, 144)):
    rooms.append(door(x - half, -544, x + half, -512, 0, height))
for west in (-1, 1):
    x0, x1 = sorted((west * 640, west * 672))
    rooms += [
        door(x0, -384, x1, -256, 0, 144), door(x0, 0, x1, 128, 0, 144),
        door(x0, -192, x1, -64, UP, 136), door(x0, 352, x1, 480, 0, 144),
        door(west * 896 - 64, 192, west * 896 + 64, 224, 0, 144),
        door(west * 896 - 64, -480, west * 896 + 64, -448, 0, 144),
    ]
rooms.append(door(832, -480, 960, -448, UP, 136))
add(*carved(rooms))


def frame(x0, y0, x1, y1, bottom, height, out=4, wide=10):
    """The wood around a doorway, standing out a little from the wall on both sides."""
    top = bottom + height
    if x1 - x0 < y1 - y0:
        x0, x1 = x0 - out, x1 + out
        add(box((x0, y0 - wide, bottom), (x1, y0, top + wide), WOOD), box((x0, y1, bottom), (x1, y1 + wide, top + wide), WOOD),
            box((x0, y0, top), (x1, y1, top + wide), WOOD))
    else:
        y0, y1 = y0 - out, y1 + out
        add(box((x0 - wide, y0, bottom), (x0, y1, top + wide), WOOD), box((x1, y0, bottom), (x1 + wide, y1, top + wide), WOOD),
            box((x0, y0, top), (x1, y1, top + wide), WOOD))


for room in rooms:
    if room.sides["t"] == WOOD and room.sides["n"] == WOOD and room.low[2] >= 0:
        frame(*room.low[:2], *room.high[:2], room.low[2], room.high[2] - room.low[2])


# --- What rooms have in common ---------------------------------------------------------------

def stairs(x0, y0, x1, y1, bottom, top, rises, texture, tread, step=16):
    """Steps going up to n, e or w, solid down to the floor."""
    count = round((top - bottom) / step)
    for i in range(count):
        z = bottom + step * i
        if rises == "n":
            low, high = (x0, y0 + (y1 - y0) / count * i), (x1, y1)
        elif rises == "e":
            low, high = (x0 + (x1 - x0) / count * i, y0), (x1, y1)
        else:
            low, high = (x0, y0), (x1 - (x1 - x0) / count * i, y1)
        add(box((*low, z), (*high, z + step), {"*": texture, "t": tread}))


def balustrade(ax, ay, bx, by, z, every=32):
    """A low railing, which can be jumped over, and shot through but not walked through."""
    along = 0 if ax != bx else 1
    (ax, bx), (ay, by) = sorted((ax, bx)), sorted((ay, by))
    length = (bx - ax, by - ay)[along]
    half = (0, 5) if along == 0 else (5, 0)
    add(box((ax - half[0], ay - half[1], z + 32), (bx + half[0], by + half[1], z + 38), WOOD),
        box((ax - half[0], ay - half[1], z), (bx + half[0], by + half[1], z + 38), CLIP))
    count = max(1, round(length / every))
    for i in range(count + 1):
        at = [ax, ay]
        at[along] += length * i / count
        wide = 5 if i in (0, count) else 3
        at[along] = min(max(at[along], (ax, ay)[along] + wide), (bx, by)[along] - wide)
        add(box((at[0] - wide, at[1] - wide, z), (at[0] + wide, at[1] + wide, z + (44 if wide == 5 else 32)), WOOD))


def light(x, y, z, much, colour="1 .8 .55"):
    things.append(entity("light", (x, y, z), light=much, _color=colour))


def flame(x, y, z, size=6):
    """Two pictures of one, crossed, so that it's there from every side."""
    picture = Texture(OWN + "flame", fit=(32, 64))
    add(box((x - size, y - 0.1, z), (x + size, y + 0.1, z + 4 * size), {"n": picture, "s": picture, "*": "common/nodraw"}),
        box((x - 0.1, y - size, z), (x + 0.1, y + size, z + 4 * size), {"e": picture, "w": picture, "*": "common/nodraw"}))


def candle(x, y, z, tall=12):
    add(box((x - 1.5, y - 1.5, z), (x + 1.5, y + 1.5, z + tall), OWN + "wax"))
    flame(x, y, z + tall, 4)


def sconce(x, y, z, way, much=170):
    """Two candles on a wall that faces `way`, an (x, y)."""
    dx, dy = way
    low, high = (x - (3 if dy else 0), y - (3 if dx else 0)), (x + (3 if dy else dx * 3), y + (3 if dx else dy * 3))
    add(box((*low, z - 10), (*high, z + 6), OWN + "brass"))
    for side in (-7, 7):
        cx, cy = x + dx * 9 + (side if dy else 0), y + dy * 9 + (side if dx else 0)
        add(box((cx - 2.5, cy - 2.5, z - 2), (cx + 2.5, cy + 2.5, z), OWN + "brass"))
        candle(cx, cy, z, 9)
    light(x + dx * 22, y + dy * 22, z + 14, much)


def chandelier(x, y, z, ceiling, radius=44, arms=8, much=420):
    add(box((x - 1.5, y - 1.5, z), (x + 1.5, y + 1.5, ceiling), OWN + "brass"),
        prism((x, y, z - 6), 9, 12, OWN + "brass", OWN + "brass", 8))
    for i in range(arms):
        a = 2 * pi * i / arms
        cx, cy = x + radius * cos(a), y + radius * sin(a)
        b = a + 2 * pi / arms
        ex, ey = x + radius * cos(b), y + radius * sin(b)
        arm = [
            [(x + (cx - x) * k, y + (cy - y) * k, z - d - t * 4, t, k) for t in (0, 0.5, 1)]
            for k, d in ((0, 0), (0.5, 26), (1, 0))
        ]
        rim = [
            [(cx + (ex - cx) * k, cy + (ey - cy) * k, z - 2 + t * 6, t, k) for t in (0, 0.5, 1)]
            for k in (0, 0.5, 1)
        ]
        add(patch(arm, OWN + "brass"), patch(rim, OWN + "brass"))
        candle(cx, cy, z, 10)
    light(x, y, z + 40, much)
    light(x, y, z - 40, much // 2)


def balloon(x, y, z, colour, down=0):
    """A balloon on a string, `down` long."""
    rubber = f"{OWN}balloon{colour}"
    add(ball((x, y, z), 15, rubber, tall=1.2), prism((x, y, z - 20), 2.5, 3, rubber, rubber, 6, top=1))
    if down:
        string = [[(x + s + (4 if i == 1 else 0), y, z - 19 - down * i / 2, 0, 0) for s in (-0.4, 0, 0.4)] for i in range(3)]
        add(patch(string, OWN + "string"))


def balloons(x, y, z, seed, count=5, down=60):
    rng = random.Random(seed)
    for i in range(count):
        a = 2 * pi * i / count + rng.uniform(-0.3, 0.3)
        balloon(x + 19 * cos(a), y + 19 * sin(a), z + rng.uniform(-10, 16), i % 4 + 1, down)


def picture(low, high, name, size):
    """Something thin on a wall, with all of a texture on it."""
    add(box(low, high, Texture(name, fit=size)))


def table(x0, y0, x1, y1, z=0, tall=32):
    add(box((x0 + 4, y0 + 4, z), (x1 - 4, y1 - 4, z + tall), Texture(OWN + "cloth", tall / 128, fit=(None, 128))))
    add(box((x0, y0, z + tall - 3), (x1, y1, z + tall), {"*": OWN + "linen"}))


def present(x, y, size, tall, kind, z=0):
    """One, with paper on every side."""
    add(box((x, y, z), (x + size, y + size, z + tall), Texture(f"{OWN}present{kind}", fit=(128, 128))))
    # A bow on top, small enough to walk over.
    cx, cy = x + size / 2, y + size / 2
    for way in (-1, 1):
        x0, x1 = sorted((cx, cx + way * 14))
        add(slope((x0, cy - 4, z + tall), (x1, cy + 4, z + tall + 7), f"{OWN}bow{kind}", "e" if way > 0 else "w"))


def pillar(x, y, bottom, top, radius=14):
    add(prism((x, y, bottom + 14), radius, top - bottom - 26, PLASTER, "common/caulk", 12),
        box((x - radius - 5, y - radius - 5, bottom), (x + radius + 5, y + radius + 5, bottom + 14), WOOD),
        box((x - radius - 5, y - radius - 5, top - 12), (x + radius + 5, y + radius + 5, top), WOOD))


def beams(x0, x1, ys, z, deep=12, wide=12):
    for y in ys:
        add(box((x0, y - wide / 2, z - deep), (x1, y + wide / 2, z), WOOD))


def item(classname, x, y, z, **keys):
    things.append(entity(classname, (x, y, z + 20), **keys))


def start(x, y, z, angle):
    things.append(entity("info_player_deathmatch", (x, y, z + 28), angle=angle))


def pad(x, y, z, apex, half=36):
    """What throws a player up to `apex`, and on from there."""
    name = f"pad{len(things)}"
    add(box((x - half, y - half, z), (x + half, y + half, z + 4), {"t": Texture(OWN + "pad", fit=(128, 128)), "*": WOOD}))
    inner = half - 8
    push = box((x - inner, y - inner, z + 4), (x + inner, y + inner, z + 20), "common/trigger", detail=False)
    things.append(entity("trigger_push", brushes=[push], target=name))
    things.append(entity("target_position", apex, targetname=name))
    light(x, y, z + 40, 90, "1 .4 .7")


# --- The hall --------------------------------------------------------------------------------

# The balcony, all the way round, on pillars.
LEDGE = {"*": WOOD, "t": PARQUET, "b": PLASTER}
for low, high in (
    ((-640, -512), (-480, 640)), ((480, -512), (640, 640)), ((-480, 448), (480, 640)), ((-480, -512), (480, -416)),
):
    add(box((*low, UP - 16), (*high, UP), LEDGE, detail=False))
for x in (-470, 470):
    for y in (-406, -192, 0, 192, 438):
        pillar(x, y, 0, UP - 16)
for x in (-240, 240):
    pillar(x, -406, 0, UP - 16)
    pillar(x, 438, 0, UP - 16)
balustrade(-478, -414, -478, 446, UP)
balustrade(478, -414, 478, 446, UP)
balustrade(-478, -414, 478, -414, UP)
balustrade(-478, 446, -118, 446, UP)
balustrade(118, 446, 478, 446, UP)

# The big stairs, up to it from the dance floor.
stairs(-112, 136, 112, 448, 0, UP, "n", WOOD, PARQUET)
for i in range(13):
    add(box((-64, 135 + 24 * i, 16 * i + 15.5), (64, 159 + 24 * i, 16 * (i + 1) + 0.5), Texture(OWN + "carpet", 1)))
for x in (-112, 112):
    for i in range(13):
        y, z = 136 + 24 * i + 12, 16 * (i + 1)
        add(box((x - 3, y - 3, z), (x + 3, y + 3, z + 32), WOOD))
    # The hand rail follows them.
    rail = [[(x + s, 148 + 288 * k, 54 + 192 * k, k * 8, j / 2) for j, s in enumerate((-5, 0, 5))] for k in (0, 0.5, 1)]
    add(patch(rail, OWN + "rail"))
    add(box((x - 6, 130, 0), (x + 6, 142, 62), WOOD))
    add(ball((x, 136, 69), 8, OWN + "brass"))

# The dance floor, a tile to a brush, and the mirror ball over it.
rng = random.Random(7)
last = {}
for i in range(8):
    for j in range(7):
        x, y = -256 + 64 * i, -352 + 64 * j
        kind = rng.choice([k for k in (1, 2, 3, 4) if k not in (last.get((i - 1, j)), last.get((i, j - 1)))])
        last[i, j] = kind
        add(box((x, y, 0), (x + 64, y + 64, 6), {"t": Texture(f"{OWN}dance{kind}", fit=(128, 128)), "*": OWN + "brass"}))
MIRROR = (0, -128, 372)
things.append(entity("func_rotating", brushes=[
    ball(MIRROR, 34, OWN + "mirrors", repeat=2),
    box((-6, -134, 366), (6, -122, 378), "common/origin", detail=False)], speed=24))
add(box((-1, -129, 404), (1, -127, 448), OWN + "brass"))
for x, y, colour in ((-150, -250, "1 .3 .7"), (150, -250, ".3 .7 1"), (-150, 0, ".6 .4 1"), (150, 0, "1 .7 .3")):
    light(x, y, 300, 260, colour)

# The cake.
for z, radius in ((6, 116), (38, 72), (70, 28)):
    add(prism((0, -128, z), radius, 32, Texture(OWN + "cake", 0.25, fit=(None, 128)), Texture(OWN + "icing", 0.5), 16))
for z, radius, count in ((38, 108, 14), (70, 65, 8)):
    for i in range(count):
        a = 2 * pi * (i + 0.5) / count
        candle(radius * cos(a), -128 + radius * sin(a), z, 9)
light(0, -128, 160, 160, "1 .75 .6")

# The tables, laid, along both sides.
for x in (-392, 392):
    table(x - 32, -320, x + 32, -16)
    for y in range(-296, -24, 64):
        candle(x, y + 32, 32, 10)
        for side in (-19, 19):
            add(prism((x + side, y, 32), 8, 1.5, OWN + "linen", OWN + "linen", 10, top=9))
    light(x, -168, 90, 170)
    balloons(x, -330, 110, x, down=70)
    balloons(x, -6, 112, x + 1, down=70)
table(-330, 176, -170, 240)
table(170, 176, 330, 240)

# Overhead, and on the walls.
beams(-640, 640, (-416, -304, 48, 160, 272, 384, 560), 448, 16, 16)
chandelier(-300, 170, 330, 448)
chandelier(300, 170, 330, 448)
for ax, ay, bx, by in ((-474, -400, 0, -128), (474, -400, 0, -128), (-474, 300, 0, -128), (474, 300, 0, -128)):
    add(hanging((ax, ay, 330), (bx, by, 400), 45, 26, OWN + "bunting", 5))
picture((-160, 628, 318), (160, 640, 398), OWN + "banner", (512, 128))
for x in (-480, -300, 300, 480):
    picture((x - 40, 636, UP + 40), (x + 40, 640, UP + 200), OWN + "window_in", (128, 256))
for x in (-480, -200, 200, 480):
    picture((x - 40, -512, UP + 40), (x + 40, -508, UP + 200), OWN + "window_in", (128, 256))
for y in (-330, 60, 300, 540):
    for x, way in ((-640, 1), (640, -1)):
        sconce(x, y, UP + 84, (way, 0))
        if y != 60 and y != -330:
            sconce(x, y, 84, (way, 0), 120)
for x in (-560, 560):
    sconce(x, 640, UP + 84, (0, -1))
sconce(-560, 640, 90, (0, -1))
sconce(560, 640, 90, (0, -1))
sconce(-200, 640, 90, (0, -1))
sconce(200, 640, 90, (0, -1))
sconce(-200, -512, 90, (0, 1), 130)
sconce(200, -512, 90, (0, 1), 130)
for x, y in ((-560, -440), (560, -440), (-560, 560), (560, 560)):
    light(x, y, 150, 110)

# --- The presents ----------------------------------------------------------------------------

# The ledge, level with the balcony, and the heap that goes up to it.
add(box((-800, -448, UP - 16), (-672, 192, UP), LEDGE, detail=False))
balustrade(-798, -446, -798, 118, UP)
for y in (-438, -230, 0, 182):
    pillar(-790, y, 0, UP - 16, 10)
for i in range(6):
    present(-1118 + 53 * i, 124, 53, round(UP / 7 * (i + 1)), i % 4 + 1)
for x, y, size, tall, kind in ((-1112, -440, 88, 72, 2), (-1104, -342, 56, 40, 3), (-1014, -436, 52, 44, 1),
                               (-1112, 40, 60, 46, 4), (-960, -150, 72, 60, 3), (-884, -140, 44, 36, 1), (-950, -72, 48, 30, 2)):
    present(x, y, size, tall, kind)
present(-1100, -428, 60, 48, 4, z=72)
chandelier(-960, -128, 290, 400, 36, 6, 380)
for y in (-320, 64):
    sconce(-1120, y, 90, (1, 0), 160)
    sconce(-1120, y, UP + 70, (1, 0), 130)
sconce(-730, 192, 90, (0, -1), 120)
beams(-1120, -672, (-352, -224, -32, 96), 400, 14, 14)
balloons(-1076, -300, 180, 9, 6, 60)
balloons(-720, -400, UP + 110, 10, 5, 60)
picture((-1120, -170, 100), (-1116, -86, 268), OWN + "window_in", (128, 256))
add(hanging((-1118, -440, 330), (-802, 186, 330), 50, 26, OWN + "bunting", 6))

# --- The bar, and the room above it ----------------------------------------------------------

add(box((976, -300, 0), (1016, 60, 44), {"*": PANEL}), box((968, -308, 44), (1024, 68, 50), WOOD))
for y in range(-296, 40, 112):
    picture((1112, y, 60), (1120, y + 104, 112), OWN + "bottles", (256, 128))
    picture((1112, y, 114), (1120, y + 104, 166), OWN + "bottles", (256, 128))
add(box((1096, -304, 0), (1120, 48, 56), PANEL))
for y in (-250, -130, -10):
    add(prism((944, y, 28), 12, 4, WOOD, OWN + "stool", 10), prism((944, y, 0), 3, 28, OWN + "brass", OWN + "brass", 6))
    light(1080, y, 112, 90)
for y in (-360, -120, 120):
    light(820, y, 130, 170)
    add(box((819, y - 1, 148), (821, y + 1, 176), OWN + "brass"),
        prism((820, y, 138), 16, 12, OWN + "brass", OWN + "bulb", 10, top=4))
beams(672, 1120, (-384, -256, -128, 0, 128), 176, 10, 12)

table(860, -210, 1000, -110, UP)
for x in (890, 930, 970):
    candle(x, -160, UP + 32)
chandelier(930, -160, UP + 130, 400, 34, 6, 330)
beams(672, 1120, (-352, -224, -32, 96), 400, 14, 14)
for y in (-320, 64):
    sconce(1120, y, UP + 84, (-1, 0))
sconce(760, 192, UP + 84, (0, -1))
sconce(1030, 192, UP + 84, (0, -1))
picture((1116, -190, UP + 24), (1120, -110, UP + 184), OWN + "window_in", (128, 256))
picture((860, 188, UP + 50), (932, 192, UP + 194), OWN + "window_in", (128, 256))
balloons(1070, 140, UP + 110, 11, 5, 60)
balloons(720, -400, UP + 110, 12, 5, 60)
# Its balcony, over the door from the bar.
add(box((784, -592, UP - 16), (1008, -480, UP), LEDGE, detail=False))
balustrade(784, -590, 784, -482, UP)
balustrade(1008, -590, 1008, -482, UP)
for x in (794, 998):
    pillar(x, -580, LAWN, UP - 16, 10)

# --- The kitchen and the cloakroom, and the cellar -------------------------------------------

add(box((760, 320, 0), (920, 400, 40), {"*": KITCHEN, "t": Texture(OWN + "plaster", 0.5)}))
add(box((1072, 240, 0), (1120, 440, 40), {"*": KITCHEN, "t": Texture(OWN + "plaster", 0.5)}))
add(box((1064, 250, 110), (1120, 430, 176), {"*": OWN + "brass"}))
for y in (285, 395):
    add(prism((1094, y, 40), 16, 18, OWN + "brass", OWN + "brass", 12))
light(1050, 340, 90, 130, "1 .6 .3")
for x, y in ((800, 300), (960, 400), (760, 560)):
    light(x, y, 130, 110, "1 .93 .8")
    add(prism((x, y, 160), 18, 16, OWN + "bulb", OWN + "bulb", 12, top=18))
# A smaller cake that never made it out.
add(prism((800, 360, 40), 22, 16, Texture(OWN + "cake", 0.125, fit=(None, 128)), Texture(OWN + "icing", 0.25), 12))

light(-896, 330, 130, 150)
add(prism((-896, 330, 160), 18, 16, OWN + "bulb", OWN + "bulb", 12, top=18))
light(-800, 540, 120, 150)
sconce(-1120, 400, 90, (1, 0), 150)
table(-1080, 270, -980, 330)

for west in (-1, 1):
    # Down from the outer end, towards the hall.
    x0, x1 = sorted((west * 696, west * 1056))
    stairs(x0, 512, x1, 640, DOWN, 0, "e" if west > 0 else "w", BRICK, STONE)
    balustrade(west * 676, 508, west * 1052, 508, 0)
    light(west * 760, 576, -60, 80, "1 .65 .35")
    light(west * 940, 576, 60, 80, "1 .75 .5")

for x in (-400, -200, 200, 400):
    for y in (330, 500):
        add(prism((x, y, DOWN), 18, 176, BRICK, BRICK, 8))
beams(-608, 608, (330, 500), -64, 16, 24)
for i, x in enumerate((-520, -430, -340, 340, 430, 520)):
    # Casks on their sides, along the south wall, with the lid to the front.
    add(prism((x, 194, DOWN + 44), 40, 70, Texture(OWN + "staves", 0.25), Texture(OWN + "lid", fit=(128, 128)), 14, axis=1))
    add(box((x - 34, 200, DOWN), (x + 34, 256, DOWN + 14), WOOD))
for x, y in ((-560, 420), (-516, 440), (560, 420), (110, 230), (152, 214), (-140, 226)):
    add(prism((x, y, DOWN), 20, 46, Texture(OWN + "staves", 0.18, fit=(None, 256)), Texture(OWN + "lid", 0.3125), 12))
for x in (-480, -300, -100, 100, 300, 480):
    sconce(x, 640, DOWN + 84, (0, -1), 190)
for x in (-240, 0, 240):
    sconce(x, 192, DOWN + 90, (0, 1), 170)
light(0, 420, DOWN + 130, 160, "1 .7 .4")
pad(0, 544, DOWN, (118, 544, 84))
for x in (-86, 86):
    add(box((x - 6, 490, 0), (x + 6, 598, 3), OWN + "brass"))

# --- The garden ------------------------------------------------------------------------------

add(box((-640, -704, LAWN), (640, -544, 0), {"*": BRICK, "t": PAVING}, detail=False))
stairs(-176, -800, 176, -704, LAWN, 0, "n", BRICK, PAVING)
for west in (-1, 1):
    x0, x1 = sorted((west * 640, west * 736))
    stairs(x0, -704, x1, -560, LAWN, 0, "e" if west < 0 else "w", BRICK, PAVING)
    # Steps up to the doors in the wings.
    stairs(west * 896 - 80, -552, west * 896 + 80, -480, LAWN, 0, "n", BRICK, PAVING)
    balustrade(west * 180, -702, west * 636, -702, 0)
for x0, y0, x1, y1 in ((-176, -896, 176, -800), (-240, -1088, 240, -896), (-1120, -760, -736, -680), (736, -760, 1120, -680)):
    add(box((x0, y0, LAWN), (x1, y1, LAWN + 1), {"t": PAVING, "*": PAVING}))
# The hedge around it, and nobody over it.
for low, high in (((-1120, -1152), (1120, -1112)), ((-1120, -1112), (-1080, -480)), ((1080, -1112), (1120, -480))):
    add(box((*low, LAWN), (*high, 72), HEDGE), box((*low, 72), (*high, 640), CLIP))
add(box((-1120, -544, 480), (1120, -480, 640), CLIP))
# Hedges to hide behind.
for x in (-1, 1):
    for low, high in (((300, -1000), (332, -840)), ((332, -872), (460, -840)), ((560, -1050), (720, -1018))):
        a, b = sorted((x * low[0], x * high[0]))
        add(box((a, low[1], LAWN), (b, high[1], 0), HEDGE))

# The fountain.
FOUNTAIN = (0, -990)
for i in range(16):
    a = 2 * pi * i / 16
    add(prism((FOUNTAIN[0] + 92 * cos(a), FOUNTAIN[1] + 92 * sin(a), LAWN), 21, 24, PAVING, PAVING, 8))
add(prism((*FOUNTAIN, LAWN + 1), 84, 15, OWN + "water", OWN + "water", 16),
    prism((*FOUNTAIN, LAWN), 20, 58, PAVING, PAVING, 12, top=14),
    prism((*FOUNTAIN, LAWN + 58), 20, 14, PAVING, OWN + "water_still", 12, top=44))
light(0, -990, 60, 200, ".5 .75 1")

# The pavilion, to the east.
for i in range(6):
    a = 2 * pi * (i + 0.5) / 6
    pillar(860 + 110 * cos(a), -930 + 110 * sin(a), LAWN, 90, 8)
add(prism((860, -930, LAWN), 136, 8, PAVING, PAVING, 12),
    prism((860, -930, 90), 146, 14, WOOD, WOOD, 12),
    prism((860, -930, 104), 150, 70, OWN + "stripes", OWN + "stripes", 12, top=10))
light(860, -930, 60, 260)

# Bulbs on strings from the house to the hedge, and lit windows in the wall.
for x in (-1000, -560, -130, 130, 560, 1000):
    y = -484 if abs(x) > 672 else -546
    add(hanging((x, y, 250), (x * 0.94, -1110, 130), 70, 32, OWN + "bulbs", 10))
    add(prism((x * 0.94, -1108, LAWN), 4, 204, WOOD, WOOD, 6))
    for k in (0.25, 0.5, 0.75):
        light(x * (1 - 0.06 * k), y + (-1110 - y) * k, 130 - 40 * (k == 0.5), 150, "1 .75 .4")
for x in (-540, -200, 200, 540):
    picture((x - 44, -548, 230), (x + 44, -544, 406), OWN + "window_out", (128, 256))
for x in (-1010, -782):
    picture((x - 36, -484, 170), (x + 36, -480, 314), OWN + "window_out", (128, 256))
picture((-250, -550, 36), (-178, -544, 180), OWN + "window_out", (128, 256))
picture((178, -550, 36), (250, -544, 180), OWN + "window_out", (128, 256))
# The eaves, and the roof.
add(box((-1120, -576, 470), (1120, -544, 486), WOOD),
    slope((-1120, -580, 486), (1120, -300, 640), Texture("gothic_wall/slateroofc", 0.5), "n"))
for x in (-624, 624):
    add(box((x - 16, -552, 0), (x + 16, -544, 470), PLASTER))
pad(896, -800, LAWN, (896, -640, UP + 72))
light(-896, -620, 60, 200)
light(896, -600, 100, 160)

# --- What there is to pick up, and where players start ---------------------------------------

item("item_health_mega", 0, -128, 102)
item("item_armor_body", -300, 420, DOWN)
item("item_armor_combat", -736, -380, UP)
item("weapon_rocketlauncher", 930, -20, UP)
item("weapon_lightning", 1060, -120, 0)
item("weapon_plasmagun", -1000, -240, 0)
item("weapon_railgun", 860, -930, LAWN + 8)
item("weapon_shotgun", 0, 544, UP)
item("weapon_shotgun", -860, -900, LAWN)
item("weapon_grenadelauncher", 300, 420, DOWN)
item("ammo_rockets", 720, 120, UP)
item("ammo_rockets", 560, -470, UP)
item("ammo_lightning", 760, 260, 0)
item("ammo_cells", -1060, -40, 0)
item("ammo_slugs", 480, -1080, LAWN)
item("ammo_shells", -560, 540, UP)
item("ammo_grenades", 500, 560, DOWN)
item("ammo_bullets", -480, -1080, LAWN)
for x, y, z in (
    (-560, -120, 0), (560, -120, 0), (-896, 440, 0), (980, 280, 0), (0, 330, DOWN),
    (-560, 200, UP), (560, 200, UP), (-300, -620, 0), (300, -620, 0),
):
    item("item_health", x, y, z)
for x, y, z in ((0, -470, UP), (0, -850, LAWN), (-500, 560, DOWN)):
    item("item_health_large", x, y, z)
for x in (-392, 392):
    for y in range(-232, -40, 64):
        item("item_armor_shard", x, y, 32)
for x, y in ((-250, 208), (250, 208)):
    item("item_health_small", x - 40, y, 32)
    item("item_health_small", x + 40, y, 32)
for x, y, z, angle in (
    (-560, -440, 0, 45), (560, -440, 0, 135), (-300, 540, 0, 200), (400, 540, 0, 340),
    (-560, 560, UP, 315), (560, -250, UP, 180), (-896, 280, 0, 90), (1000, 460, 0, 200),
    (-900, -360, 0, 90), (-736, 0, UP, 180), (760, -380, 0, 70), (760, 100, UP, 250),
    (-540, 330, DOWN, 45), (540, 330, DOWN, 135), (-1000, -1040, LAWN, 45), (1020, -1060, LAWN, 135),
    (-560, -640, 0, 270), (500, -960, LAWN, 90),
):
    start(x, y, z, angle)
things.append(entity("info_player_intermission", (-420, -380, 330), angles="18 38 0"))


# --- How it's written ------------------------------------------------------------------------

def make(name):
    return name, TEXTURES[name]()


def main(folder):
    for part in ("maps", "scripts", "textures/banquet"):
        (folder / part).mkdir(parents=True, exist_ok=True)
    keys = dict(message="Banquet", _ambient=6, _color="1 .85 .7", gridsize="64 64 128", _minlight=4)
    (folder / "maps" / "banquet.map").write_text(entity("worldspawn", brushes=world, **keys) + "".join(things))
    (folder / "scripts" / "banquet.shader").write_text((Path(__file__).parent / "banquet.shader").read_text())
    (folder / "scripts" / "shaderlist.txt").write_text("banquet\n")
    with ProcessPoolExecutor() as pool:
        for name, picture in pool.map(make, TEXTURES):
            (folder / "textures" / "banquet" / f"{name}.png").write_bytes(picture)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
