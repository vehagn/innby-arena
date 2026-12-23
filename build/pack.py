"""Packs what one map needs out of OpenArena's data: the files named in files.txt, the
game's code and this folder's settings. Each .pk3, which is a zip, has what one side of a
match opens: the browser's, to draw it, and the server's, to play it.

    python3 pack.py {folder of .pk3 files} {folder of .qvm files} {browser.pk3} {server.pk3}
"""
import sys
import zipfile
from pathlib import Path

here = Path(__file__).parent
data, code, browser, server = map(Path, sys.argv[1:])

wanted = {}
for line in (here / "files.txt").read_text().splitlines():
    if line.strip() and not line.startswith("#"):
        wanted[line.strip().lower()] = line.strip()

# The engine takes a file from the last .pk3 by name that has it, whatever the case, and
# where two shaders have one name, it goes by the order it finds their files in. So they're
# packed in the order it would find them in the whole of the data.
files = {}
for pk3 in sorted(data.glob("*.pk3"), key=lambda path: path.name.lower(), reverse=True):
    with zipfile.ZipFile(pk3) as archive:
        for entry in archive.infolist():
            name = wanted.pop(entry.filename.lower(), None)
            if name:
                files[name] = archive.read(entry)
if wanted:
    sys.exit("not in OpenArena's data: " + ", ".join(wanted.values()))
for module in ("cgame", "qagame", "ui"):
    files[f"vm/{module}.qvm"] = (code / f"{module}.qvm").read_bytes()
for settings in ("default.cfg", "player.cfg", "match.cfg"):
    files[settings] = (here / settings).read_bytes()

# The bots and what they know of the map, the rules, and the match are the server's alone.
SERVER = ("botfiles/", "vm/qagame.qvm", "match.cfg", "sprees.dat")
# The map, the bots' names and the engine's first settings are both's. The rest is to look at.
BOTH = ("maps/", "scripts/arenas.txt", "scripts/bots.txt", "scripts/085p.arena", "default.cfg")


def pack(out, wants):
    """Packs with fixed dates, so the same files give the same bytes."""
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, content in files.items():
            if wants(name):
                archive.writestr(zipfile.ZipInfo(name), content, zipfile.ZIP_DEFLATED, 9)
        count = len(archive.namelist())
    print(f"{out}: {count} files, {out.stat().st_size / 1e6:.1f} MB")


pack(browser, lambda name: not name.startswith(SERVER) and not name.endswith(".aas"))
pack(server, lambda name: name.startswith(SERVER + BOTH))
