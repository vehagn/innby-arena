# Arena for Innby

[OpenArena](https://openarena.ws/), a free shooter on Quake III Arena's engine, as a
minigame for [Innby](https://github.com/vehagn/innby): a map of the player's choice, three
bots, three minutes, and the player's frags on the event's high score table. Or up to eight
guests of an event play each other. They play in their browsers, with a mouse and a keyboard
or on a touch screen, in a match on this game's server, which counts the frags.

Innby knows nothing of it but its name, where it is and its key. It's in a repository of its
own because it's big, takes a gigabyte to build, and is under the GPL, and Innby is none of
those.

## Installing it

Innby's chart has this one in it, to turn on with `arena.enabled`. The game needs a hostname
of its own:

```yaml
arena:
  enabled: true
  url: https://arena.example.com
  httpRoute:
    enabled: true
    parentRefs: [{ name: external, namespace: gateway }]
```

Hosts then turn Arena on for an event, on its Games tab.

Its key, which proves to Innby that a score is from the game, is worked out as the pod
starts: an init container with Innby's image has the link key it comes from, and leaves the
game only its own. One that's given in `key` is used instead.

It can be installed by itself too, in the namespace Innby is in. The values are the same,
without `arena:` around them, and `internalUrl` says where Innby's internal API is. It knows
nothing of Innby's image or Secret then, so it has to be given the key, which Innby prints:

```sh
kubectl create secret generic innby-arena-key --namespace innby \
  --from-literal=INNBY_GAME_KEY_ARENA="$(innby game-key arena)"
helm install innby-arena oci://ghcr.io/vehagn/charts/innby-arena --version 0.3.1 \
  --namespace innby --values arena-values.yaml --set internalUrl=http://innby-internal:8083 \
  --set key.existingSecret=innby-arena-key
```

Innby then has to be told of it, in its own values:

```yaml
extraConfig:
  INNBY_GAMES: "arena:points:server:Arena"
  INNBY_GAME_URL_ARENA: https://arena.example.com
games:
  internal:
    enabled: true
    podLabels: { app.kubernetes.io/name: innby-arena }
```

[`values.yaml`](charts/innby-arena/values.yaml) says what else there is to set. Without
Kubernetes, the image is `ghcr.io/vehagn/innby-arena`, for amd64 and arm64, and
[`server/serve.js`](server/serve.js) says which variables it goes by.

**A match takes about 90 MB**, for as long as it lasts, and of a processor's core a few
hundredths for one guest and under a tenth for eight. There are at most eight at once, or as
many as `matches` says, and whoever comes then is asked to try again in a few minutes. So the
chart gives it 1 GB, which is for eight.

## How it works

| Folder | |
|---|---|
| `build/` | `build.sh` fetches the engine, the game's code, OpenArena's data, Emscripten and what compiles maps, each pinned, and builds `dist/` |
| `build/engine.patch` | What's changed in the engine: its server is built for Node.js, its packets go through JavaScript, and the page and the server get the few calls they need |
| `build/files.txt`, `maps/`, `pack.py` | Which of OpenArena's files every match needs, and which each map does, and what packs them, for the browser and for the server |
| `build/banquet/` | The Banquet, a map of our own: `banquet.py` builds it of `brushes.py`'s blocks, `paint.py` paints its textures, and `banquet.shader` says how they shine and move |
| `build/match.cfg` | The round, on the server: its bots and length |
| `build/default.cfg`, `player.cfg` | The keys, and what else is the guest's own |
| `server/` | `serve.js` serves it all, `rounds.js` says who may play, `arena.js` and `match.js` run the matches, each in a thread of its own, and `innby.js` is all that asks anything of Innby |
| `page/` | The page: `page.js` starts the engine in the browser, and joins it to a match. `maps.js` has the maps to choose from, for the server too, and `maps/` a picture of each. `touch.js` is the controls for a touch screen |
| `charts/innby-arena/` | The Helm chart |

The engine is its own client and server, as in any game of Quake over a network, both in
WebAssembly. Its packets go in the messages of a WebSocket instead of over UDP, which
browsers don't have. The server has the map, moves everyone and decides what hits; the
browser sends which keys are down and where the mouse points, and draws what comes back.

**Starting it** is the slow part, above all on a phone. By itself, the engine has the browser
compile its 115 graphics programs twice before the first match. Here each is compiled when it's
first drawn with, which comes to about 15. The browser can do nothing else while the engine
loads, so the page says beforehand what comes next, and why if the engine stops.

**The light** is worked out in 32 bits. By itself, the engine asks for `mediump`, which many
phones take to mean 16: too few, so that walls came out white. A computer mostly uses 32
whatever it's asked for, so look at a change to how things are drawn on a phone as well.

**Scores can't be made up.** The frags are the server's own count, of a match that lasts
three minutes by its own clock, and nothing the browser sends is a score. The server takes
only what playing needs. Someone who only looks on has no score, though the engine shows them
that of whoever they follow, and the game's other commands, such as those to change sides,
vote or cheat, are ignored. What it can't tell is who's playing. Programs that aim for the
player are as old as the game, and one written for this would score.

**Only guests get a match**, as Innby tells the server whose token a player has, unless the
server has no key to ask with. The round goes on without the player when they let go of the
mouse, since it isn't the browser's to pause, and one whose connection is lost has no score.

**On a touch screen**, the left thumb walks and the right one aims, also while it holds one of
the buttons, to shoot, jump or change weapon. A tap by the right one shoots too, once. The match takes the whole screen, on its side
where the browser lets a page turn it, which an iPhone doesn't. Whichever chose to play, a
finger or a mouse, is what it's played with. It's harder than with a mouse, and the scores are
in the same table.

**Playing together**, guests share a match with others at their event, and never with those
at another. The first to choose it starts one, and others can join in its first two minutes,
up to eight; whoever comes later, or ninth, starts another. Bots make up the numbers to four,
and make way for guests after that. Every map has nine places to start from or more, so more
than eight players would land on each other.

At the end everyone sees everyone's frags, but they aren't scores: friends could stand still
for each other, and seven players don't compare with three bots.

Players see each other's names as Innby's guest list shows them, whatever their browsers say,
and can't write to each other. The game has only plain letters, so Åse is Ase in it and 王明
is Guest and a number, but the list at the end has every name as it is.

**There are six maps**, small ones for the few and large ones for a full match. Five are
OpenArena's, and the Banquet was made for Innby: a party with a dance floor, a cake to climb, a
cellar and a garden. Someone who plays alone chooses theirs, and so does whoever starts a match
together: the others join them there. All the scores are in one table, whichever map they're
from, since everyone has the same choice. The browser downloads 28 MB the first time, and then
1 to 5 MB for each map, once it's to be played on.

| Map | | Places to start from | Download | Frags in all, by four bots and by eight |
|---|---|---|---|---|
| Aggressive Tendencies (`aggressor`) | Small | 9 | 1.0 MB | 13, 49 |
| Shine in the Atmosphere (`oa_shine`) | Medium | 13 | 1.4 MB | 13, 39 |
| Slime Facility (`slimefac`) | Medium | 16 | 2.4 MB | 11, 42 |
| Strange House (`oa_shouse`) | Large | 20 | 2.0 MB | 6, 44 |
| Monastery at Night (`czest1dm`) | Large | 30 | 4.6 MB | 8, 30 |
| The Banquet (`banquet`) | Large | 18 | 2.1 MB | 10, 26 |

**Guests are told before they join.** Innby's privacy notice leaves it to a game's own page to
say that others see who's playing, so this one does, beside the button and in each of Innby's
languages (`NAMES` in `page/page.js`). The server asks Innby for the name of nobody who plays
alone, keeps none past the match, and logs none.

**Nothing stays on the guest's device** but the browser's cache: the engine's files,
settings with them, are in memory. The page loads nothing from anywhere else.

## What it asks of Innby

Innby's [docs/games.md](https://github.com/vehagn/innby/blob/main/docs/games.md) has what a
game may ask. This one uses:

- the guest's score token and language, in the fragment of the address Innby links to;
- `POST` and `GET /internal/games/arena/scores`, to keep a score and to show the table;
- `GET /internal/games/arena/player`, for whose token it is and at which event, with
  `?name=true` when they've chosen to play together.

## Working on it

```sh
just build   # dist/, the first time from a gigabyte of downloads and in some minutes
just test    # node --test; with dist/ there, on a real match too
just serve   # on :8084; without a key anyone may play, and no scores are kept
just image   # the image, for this machine
just chart   # lints and renders the chart, and checks what comes out
just release 0.2.0   # bumps the version, tags it, and once you say so, publishes it
```

`just build` needs Linux, with git, curl, unzip, cmake, make, a C and a C++ compiler,
pkg-config, python3 and dpkg-deb. Compiling the Banquet takes some headers too, which on
Debian and Ubuntu are in `libglib2.0-dev`, `libjpeg-dev`, `libminizip-dev`, `libpng-dev`,
`libwebp-dev` and `libxml2-dev`. `dist/` is the same for every machine, so one built elsewhere
will do. After a change in `build/`, `match.cfg` too, build it again.

**To change the Banquet**, edit `build/banquet/banquet.py`, whose lengths are the engine's
units: a player is 56 tall, steps up 18 and jumps about 45, and bots don't jump onto what's
higher than 32. A hole to the outside stops the build, which then says "leaked".

**To add a map**, one of OpenArena's with an `.aas`, by which the bots know it, and nine
`info_player_deathmatch` or more:

1. List the files that it alone needs in `build/maps/{id}.txt`. Playing it with all of the
   data and `+set fs_debug 1` has the engine say what it opens. What's in another map's list
   too goes in `build/files.txt` instead.
2. Add it to `page/maps.js`, with a picture of it as `page/maps/{id}.jpg`, 480 by 270.
3. `just build`, and `just test`, which plays it for a moment.

To play it with an Innby from a checkout (`just up` there), add this to its `.env`, and
start this one with the key `just innby game-key arena` prints, in `INNBY_GAME_KEY_ARENA`:

```sh
INNBY_GAMES="arena:points:server:Arena; …"
INNBY_GAME_URL_ARENA=http://localhost:8084
```

CI builds and tests every change. On `main` it publishes the image as `latest`, and for a tag
`v1.2.3` as that, with the chart, whose `version` and `appVersion` have to be the tag's.
`just release` sees to that, and makes the GitHub release too, so it needs
[`gh`](https://cli.github.com). Innby's chart names the version of this one that it brings
along, so a release gets to Innby once that's changed there.

## Licences

What was written for this game, in `server/`, `page/`, `test/` and `charts/`, is under the
[MIT licence](LICENCE), as Innby is, and so is what's in `build/banquet/`. The pictures in
`page/maps/` show OpenArena's textures, and go by its licence. The rest isn't ours:

| Part | From | Licence |
|---|---|---|
| The engine, and `build/engine.patch` | [ioquake3](https://github.com/ioquake/ioq3) | [GPL-2.0-or-later](build/COPYING.txt) |
| The game's code | [OpenArena/gamecode](https://github.com/OpenArena/gamecode) | GPL-2.0-or-later |
| The maps, models, textures, sounds and music | OpenArena 0.8.8, as [Ubuntu packages it](https://packages.ubuntu.com/source/noble/openarena-data) | GPL-2.0-or-later |

None of it is Quake III Arena's: only that game's engine is free, not its maps, models,
textures or sounds.

Whoever serves the game passes it on, and the GPL asks them to give its text and its
source with it. So `dist/`, and the image with it, has both, linked from the page:
`COPYING.txt`, `CREDITS.txt`, and `source.tar.gz`, with the engine's and the game's code and
what's in `build/`. The data is mostly its own source; what the artists made it from is in
Ubuntu's source packages:
[openarena-data](https://packages.ubuntu.com/source/noble/openarena-data),
[-maps](https://packages.ubuntu.com/source/noble/openarena-maps),
[-players](https://packages.ubuntu.com/source/noble/openarena-players),
[-misc](https://packages.ubuntu.com/source/noble/openarena-misc),
[-textures](https://packages.ubuntu.com/source/noble/openarena-textures),
[-085-data](https://packages.ubuntu.com/source/noble/openarena-085-data) and
[-088-data](https://packages.ubuntu.com/source/noble/openarena-088-data).
