"""Packs what the maps need out of OpenArena's data: the files named in files.txt, which every
match opens, those in maps/, which one map alone does, the game's code, this folder's settings
and all that was made for the Banquet, a map of our own. Each .pk3, which is a zip, has what
one side of a match opens: the browser's, to draw it, and the server's, to play it. Each map
is in one of its own, so a guest downloads only those they play on.

    python3 pack.py {folder of .pk3 files} {folder of .qvm files} {the Banquet's folder} {dist}
"""
import sys
import zipfile
from pathlib import Path

here = Path(__file__).parent
data, code, banquet, dist = map(Path, sys.argv[1:])


def listed(path):
    lines = map(str.strip, path.read_text().splitlines())
    return [line for line in lines if line and not line.startswith("#")]


COMMON = "arena"
lists = {COMMON: listed(here / "files.txt")}
lists |= {path.stem: listed(path) for path in sorted((here / "maps").glob("*.txt"))}
wanted = {name.lower(): (pack, name) for pack, names in lists.items() for name in names}
if len(wanted) < sum(map(len, lists.values())):
    sys.exit("a file is listed twice: what more than one map opens is in files.txt")

# The engine takes a file from the last .pk3 by name that has it, whatever the case, and
# where two shaders have one name, it goes by the order it finds their files in. So they're
# packed in the order it would find them in the whole of the data, all of them in files.txt.
packs = {pack: {} for pack in lists}
for pk3 in sorted(data.glob("*.pk3"), key=lambda path: path.name.lower(), reverse=True):
    with zipfile.ZipFile(pk3) as archive:
        for entry in archive.infolist():
            pack, name = wanted.pop(entry.filename.lower(), (None, None))
            if name:
                packs[pack][name] = archive.read(entry)
if wanted:
    sys.exit("not in OpenArena's data: " + ", ".join(name for _, name in wanted.values()))
common = packs.pop(COMMON)
for module in ("cgame", "qagame", "ui"):
    common[f"vm/{module}.qvm"] = (code / f"{module}.qvm").read_bytes()
for settings in ("default.cfg", "player.cfg", "match.cfg"):
    common[settings] = (here / settings).read_bytes()
for path in sorted(banquet.rglob("*")):
    if path.suffix in (".bsp", ".aas", ".shader", ".png"):
        packs["banquet"][path.relative_to(banquet).as_posix()] = path.read_bytes()

# The bots and what they know of a map, the rules, and the match are the server's alone.
SERVER = ("botfiles/", "vm/qagame.qvm", "match.cfg", "sprees.dat")
# The maps, the bots' names and the engine's first settings are both's. The rest is to look at.
BOTH = ("maps/", "scripts/arenas.txt", "scripts/bots.txt", "scripts/085p.arena", "default.cfg")


def write(out, files, wants):
    """Packs with fixed dates, so the same files give the same bytes."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, content in files.items():
            if wants(name):
                archive.writestr(zipfile.ZipInfo(name), content, zipfile.ZIP_DEFLATED, 9)
        count = len(archive.namelist())
    print(f"{out}: {count} files, {out.stat().st_size / 1e6:.1f} MB")


def browsers(name):
    return not name.startswith(SERVER) and not name.endswith(".aas")


def servers(name):
    return name.startswith(SERVER + BOTH)


write(dist / "arena.pk3", common, browsers)
write(dist / "server" / "server.pk3", common, servers)
for name, files in packs.items():
    write(dist / "maps" / f"{name}.pk3", files, browsers)
    write(dist / "server" / "maps" / f"{name}.pk3", files, servers)
