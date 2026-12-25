"""What a map is written with: boxes, prisms and curves as the text q3map2 reads, and rooms cut
out of the solid, which come out watertight however they meet."""
from itertools import product
from math import cos, pi, sin

DETAIL = 1 << 27
CAULK = "common/caulk"


class Texture:
    """A texture on a face: at a scale, or for all of it to be on that face once, `fit` with its
    size in pixels, or None for the way that goes by the scale."""

    def __init__(self, name, scale=0.5, fit=None):
        self.name, self.scale, self.fit = name, scale, fit


def as_texture(texture):
    return texture if isinstance(texture, Texture) else Texture(texture)


def number(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def face(points, normal, texture, bounds):
    """One side of a brush: a plane by three of its points, and how the texture lies on it."""
    a, b, c = points
    u, v = [p - q for p, q in zip(a, b)], [p - q for p, q in zip(c, b)]
    cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(p * q for p, q in zip(cross, normal)) < 0:
        a, c = c, a
    texture = as_texture(texture)
    across = down = texture.scale
    left = top = 0
    if texture.fit:
        # The engine lays a texture along the two axes that a face is most square to.
        most = max(range(3), key=lambda i: abs(normal[i]) + (i == 2) * 1e-3)
        s, t = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[most]
        low, high = bounds
        if texture.fit[0]:
            across = (high[s] - low[s]) / texture.fit[0]
            left = -low[s] / across
        if texture.fit[1]:
            down = (high[t] - low[t]) / texture.fit[1]
            top = high[t] / down
    points = " ".join("( " + " ".join(map(number, p)) + " )" for p in (a, b, c))
    return points, texture.name, f"{number(left)} {number(top)} 0 {number(across)} {number(down)}"


def written(faces, detail):
    lines = [f"{points} {name} {lies} {DETAIL if detail else 0} 0 0" for points, name, lies in faces]
    return "{\n" + "\n".join(lines) + "\n}\n"


def box(low, high, texture, detail=True):
    """`texture` is one for all of it, or by side: n, s, e, w, t(op), b(ottom), and * for the rest."""
    low, high = [min(p, q) for p, q in zip(low, high)], [max(p, q) for p, q in zip(low, high)]
    sides = texture if isinstance(texture, dict) else {"*": texture}
    (x0, y0, z0), (x1, y1, z1) = low, high
    faces = []
    for side, normal, points in (
        ("e", (1, 0, 0), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1))),
        ("w", (-1, 0, 0), ((x0, y0, z0), (x0, y1, z0), (x0, y1, z1))),
        ("n", (0, 1, 0), ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1))),
        ("s", (0, -1, 0), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1))),
        ("t", (0, 0, 1), ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1))),
        ("b", (0, 0, -1), ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0))),
    ):
        faces.append(face(points, normal, sides.get(side, sides.get("*", CAULK)), (low, high)))
    return written(faces, detail)


def prism(centre, radius, length, side, end, sides=12, axis=2, top=None, detail=True):
    """A round thing with flat sides, along an axis, and narrower at its far end if `top` says so."""
    other = [i for i in range(3) if i != axis]
    far = radius if top is None else top

    def at(angle, r, along):
        point = [0, 0, 0]
        point[other[0]] = centre[other[0]] + r * cos(angle)
        point[other[1]] = centre[other[1]] + r * sin(angle)
        point[axis] = centre[axis] + along
        return tuple(point)

    turn = 2 * pi / sides
    corners = [turn * (i + 0.5) for i in range(sides)]
    points = [at(a, r, l) for a in corners for r, l in ((radius, 0), (far, length))]
    bounds = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
    faces = []
    for i in range(sides):
        a, b, middle = corners[i], corners[i] + turn, corners[i] + turn / 2
        normal = [0, 0, 0]
        normal[other[0]], normal[other[1]] = cos(middle), sin(middle)
        faces.append(face((at(a, radius, 0), at(b, radius, 0), at(b, far, length)), normal, side, bounds))
    for along, way, r in ((0, -1, radius), (length, 1, far)):
        normal = [0, 0, 0]
        normal[axis] = way
        faces.append(face((at(0, r, along), at(2, r, along), at(4, r, along)), normal, end, bounds))
    return written(faces, detail)


def slope(low, high, texture, rises, detail=True):
    """Half a box, whose top goes up from its low edge towards n, e or w."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    up = {"n": (0, 1), "e": (1, 0), "w": (-1, 0)}[rises]
    normal = (-up[0] * (z1 - z0) / (x1 - x0), -up[1] * (z1 - z0) / (y1 - y0), 1)
    height = lambda x, y: z1 if (x, y) in {
        "n": ((x0, y1), (x1, y1)), "e": ((x1, y0), (x1, y1)), "w": ((x0, y0), (x0, y1))}[rises] else z0
    top = [(x, y, height(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1))]
    sides = {
        "bottom": (((x0, y0, z0), (x1, y0, z0), (x1, y1, z0)), (0, 0, -1)),
        "w": (((x1, y0, z0), (x1, y1, z0), (x1, y1, z1)), (1, 0, 0)),
        "e": (((x0, y0, z0), (x0, y1, z0), (x0, y1, z1)), (-1, 0, 0)),
        "n": (((x0, y0, z0), (x1, y0, z0), (x1, y0, z1)), (0, -1, 0)),
        "s": (((x0, y1, z0), (x1, y1, z0), (x1, y1, z1)), (0, 1, 0)),
    }
    # The low edge has no side: the top comes down to it.
    faces = [face(top, normal, texture, (low, high))]
    faces += [face(points, out, texture, (low, high)) for side, (points, out) in sides.items() if side != rises]
    return written(faces, detail)


def patch(rows, name):
    """A curve through every other point of a grid, each (x, y, z, s, t)."""
    lines = "\n".join("( " + " ".join("( " + " ".join(map(number, p)) + " )" for p in row) + " )" for row in rows)
    return f"{{\npatchDef2\n{{\n{name}\n( {len(rows)} {len(rows[0])} 0 0 0 )\n(\n{lines}\n)\n}}\n}}\n"


def ball(centre, radius, name, tall=1, repeat=1):
    """A sphere, or an egg if it's `tall`."""
    x, y, z = centre
    around = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0)]
    down = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]
    return patch([[(x + radius * r * u, y + radius * r * v, z + radius * tall * h, repeat * i / 4, repeat * j / 4)
                   for j, (r, h) in enumerate(down)] for i, (u, v) in enumerate(around)], name)


def hanging(start, end, sag, height, name, repeat):
    """A string of something between two points, which hangs in the middle."""
    middle = [(p + q) / 2 for p, q in zip(start, end)]
    middle[2] -= 2 * sag
    points = [start, tuple(middle), end]
    rows = [[(x, y, z - height * j / 2, repeat * i / 2, j / 2) for j in range(3)] for i, (x, y, z) in enumerate(points)]
    return patch(rows, name)


class Room:
    """A box of air, and what's on its sides: `floor`, `ceiling` and `walls`, or n, s, e and w."""

    def __init__(self, low, high, floor=CAULK, ceiling=CAULK, walls=CAULK, **sides):
        self.low, self.high = low, high
        self.sides = {"t": ceiling, "b": floor} | {side: sides.get(side, walls) for side in "nsew"}


def carved(rooms, thick=32):
    """The solid around the rooms, and between them, as few boxes, each of whose sides shows one
    texture. Where rooms overlap there's one room, and the later one's sides."""
    edges = []
    for axis in range(3):
        at = {room.low[axis] for room in rooms} | {room.high[axis] for room in rooms}
        edges.append(sorted(at | {min(at) - thick, max(at) + thick}))
    size = [len(at) - 1 for at in edges]

    def cells(low, high):
        return product(*map(range, low, high))

    air = {}
    for room in rooms:
        low, high = ([edges[i].index(corner[i]) for i in range(3)] for corner in (room.low, room.high))
        air |= dict.fromkeys(cells(low, high), room)

    def shown(low, high):
        """The texture on each side of a box of solid, or None if there are two on one."""
        sides = {}
        # Each side is what the room beyond it has on the side towards it.
        for side, towards, axis, way in (
            ("e", "w", 0, 1), ("w", "e", 0, -1), ("n", "s", 1, 1), ("s", "n", 1, -1), ("t", "b", 2, 1), ("b", "t", 2, -1),
        ):
            a, b = list(low), list(high)
            a[axis], b[axis] = (high[axis], high[axis] + 1) if way > 0 else (low[axis] - 1, low[axis])
            textures = {air[cell].sides[towards] for cell in cells(a, b) if cell in air}
            if len(textures) > 1:
                return None
            sides[side] = textures.pop() if textures else None
        return sides

    done = set(air)
    brushes = []
    for low in product(*map(range, size)):
        if low in done:
            continue
        # As far as it goes one way, then the next.
        high = [i + 1 for i in low]
        for axis in range(3):
            while high[axis] < size[axis]:
                a, b = list(low), list(high)
                a[axis], b[axis] = high[axis], high[axis] + 1
                if not done.isdisjoint(cells(a, b)) or not shown(low, b):
                    break
                high = b
        done.update(cells(low, high))
        sides = shown(low, high)
        if any(sides.values()):
            corners = ([edges[i][at[i]] for i in range(3)] for at in (low, high))
            brushes.append(box(*corners, {side: texture or CAULK for side, texture in sides.items()}, detail=False))
    return brushes


def entity(classname, at=None, brushes=(), **keys):
    if at:
        keys["origin"] = " ".join(map(number, at))
    lines = "".join(f'"{key}" "{value}"\n' for key, value in {"classname": classname, **keys}.items())
    return "{\n" + lines + "".join(brushes) + "}\n"
