// One match of Arena, in a thread of its own that arena.js starts, on the map it says: the
// game's server, in WebAssembly, with its bots and the guests who join, each at a seat of
// their own. It says when it's ready for them, starts the clock once the first is in, says
// who's gone, and how many frags each has when the time is up.
import { readFileSync } from "node:fs";
import { parentPort, workerData } from "node:worker_threads";

import ioq3ded from "../dist/server/ioq3ded.js";

/** How long a guest has to join, while their browser downloads the map and loads it. */
const JOIN_MS = 120_000;
/** How often to look whether they have, and whether the time is up. */
const LOOK_MS = 50;

/** The guests, by seat: until when they may join, and whether they have. */
const guests = new Map();
/** What each is called in the match, by seat. */
const names = {};
const received = [];

const settings = {
  com_basegame: "baseoa",
  fs_basepath: "/",
  // No connection to anything but the guests: see build/engine.patch.
  net_enabled: 0,
  dedicated: 1,
  sv_pure: 0,
  innby_map: `map ${workerData.map}`,
  // As much memory as the maps and their bots need, in megabytes, and some.
  com_hunkMegs: 24,
  com_zoneMegs: 16,
};

const match = await ioq3ded({
  arguments: [
    ...Object.entries(settings).flatMap(([name, value]) => ["+set", name, String(value)]),
    "+exec", "match.cfg",
  ],
  names,
  received,
  send: (seat, packet) => parentPort.postMessage({ seat, packet }, [packet.buffer]),
  print: () => {},
  printErr: () => {},
  preRun: [({ FS }) => {
    FS.mkdirTree("/baseoa");
    for (const file of ["server.pk3", `maps/${workerData.map}.pk3`]) {
      const data = readFileSync(new URL(`../dist/server/${file}`, import.meta.url));
      FS.writeFile(`/baseoa/${file.split("/").at(-1)}`, data);
    }
  }],
});

parentPort.on("message", ({ seat, packet, name }) => {
  if (packet) {
    if (guests.has(seat)) received.push([seat, packet]);
  } else if (name) {
    names[seat] = name;
    guests.set(seat, { until: performance.now() + JOIN_MS, playing: false });
    parentPort.postMessage({ seat, ready: true });
  } else {
    leave(seat);
  }
});

function leave(seat) {
  if (guests.delete(seat)) match._Innby_Leave(seat);
}

/** When the clock was started. */
let began = null;
setInterval(() => {
  for (const [seat, guest] of guests) {
    const playing = Boolean(match._Innby_Playing(seat));
    if (playing && !guest.playing) {
      guest.playing = true;
      if (began === null) {
        match._Innby_Begin();
        parentPort.postMessage({ began: true });
        began = performance.now();
      }
    } else if (!playing && (guest.playing || performance.now() > guest.until)) {
      // Gone, as when their browser fell silent, or never came.
      leave(seat);
      parentPort.postMessage({ seat, gone: true });
    }
  }
  // Not before it has begun again: until then the clock is the one it was loaded with.
  if (began !== null && performance.now() - began > 1_000 && match._Innby_Over()) {
    // The game can count below nothing, which isn't a score.
    parentPort.postMessage({ frags: [...guests.keys()].map((seat) => [seat, Math.max(0, match._Innby_Frags(seat))]) });
  }
}, LOOK_MS);
