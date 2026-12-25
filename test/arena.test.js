// What's around the engine: the files its match asks for, which side sets what, and who plays
// in which match. With the engine there too, as `just build` makes it, a real one.
import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import { readdir, readFile } from "node:fs/promises";
import { test } from "node:test";

import { MAPS } from "../page/maps.js";
import { arena, built, plain, play } from "../server/arena.js";

const read = (file) => readFile(new URL(`../${file}`, import.meta.url), "utf8");

test("the maps there are to choose from are the ones packed, each with its picture", async () => {
  const [packed, pictures] = [await readdir(new URL("../build/maps", import.meta.url)), await readdir(new URL("../page/maps", import.meta.url))];
  assert.deepEqual(packed.sort(), MAPS.map(({ id }) => `${id}.txt`).sort());
  assert.deepEqual(pictures.sort(), MAPS.map(({ id }) => `${id}.jpg`).sort());
  for (const { id } of MAPS) {
    // Ours isn't in OpenArena's data: build.sh makes it, .aas and all.
    if (id === "banquet") continue;
    const files = (await read(`build/maps/${id}.txt`)).toLowerCase().split("\n");
    // The .aas is the map as the bots know it: without it, they stand still.
    for (const kind of ["bsp", "aas"]) assert.ok(files.includes(`maps/${id}.${kind}`), `${id}.${kind}`);
  }
});

test("the match's bots are among the files packed", async () => {
  const match = await read("build/match.cfg");
  const files = (await read("build/files.txt")).toLowerCase().split("\n");
  const bots = [...match.matchAll(/^addbot (\S+)/gm)].map(([, bot]) => bot);
  assert.equal(bots.length, 3);
  // The player's own is Sarge, the engine's choice for whoever makes none.
  for (const who of [...bots, "sarge"]) {
    assert.ok(files.some((file) => file.startsWith(`models/players/${who}/`)), who);
  }
});

test("the round's rules are the server's file, and the guest's look is the browser's", async () => {
  const sets = (file) => [...file.matchAll(/^set (\w+)/gm)].map(([, name]) => name);
  const [player, match] = [await read("build/player.cfg"), await read("build/match.cfg")];
  for (const name of ["timelimit", "g_gametype", "sv_maxclients"]) assert.ok(sets(match).includes(name), name);
  // On its own, the browser's engine has no map to play on: it joins the server's.
  assert.doesNotMatch(player, /^(map|addbot) /m);
  for (const name of sets(player)) assert.match(name, /^(name|c[gl]_\w+|com_blood)$/);
});

test("guests are told that others see their name in every language Innby may give", async () => {
  const page = await read("page/page.js");
  // The kinds of English are told in the one.
  for (const lang of ["en", "nb", "nn", "zh-hans", "zh-hant"]) {
    assert.match(page, new RegExp(`^  "?${lang}"?: .*Play together`, "m"), lang);
  }
});

/** An arena of matches that do as they're told, and what lets someone into it. */
function matches(most) {
  const threads = [];
  const play = arena((map) => {
    const thread = Object.assign(new EventEmitter(), {
      map,
      heard: [],
      postMessage: (said) => thread.heard.push(said),
      terminate: () => { thread.stopped = true; },
    });
    threads.push(thread);
    return thread;
  }, most);
  const join = (event, name, together = true, map = undefined) => {
    const connection = Object.assign(new EventEmitter(), {
      waiting: 0,
      got: [],
      send: (data) => connection.got.push(typeof data === "string" ? JSON.parse(data) : data),
      close: () => connection.emit("close"),
    });
    const result = play(connection, { event, name, asks: { together, map } });
    // A test looks at those it means to.
    result.catch(() => {});
    return { connection, result };
  };
  return { threads, join };
}

test("those who play together share a match with their own event's, and nobody else's", async () => {
  const { threads, join } = matches();
  join("party", "Kari N.");
  join("party", "Ola N.");
  join("wedding", "Per P.");
  join("party", "Kari N.", false);
  assert.deepEqual(threads.map((thread) => thread.heard), [
    [{ seat: 1, name: "Kari N." }, { seat: 2, name: "Ola N." }],
    [{ seat: 1, name: "Per P." }],
    [{ seat: 1, name: "You" }],
  ]);
  // Eight fill it, and the next has another.
  for (let i = 0; i < 6; i++) join("party");
  assert.equal(threads.length, 3);
  assert.equal(threads[0].heard.length, 8);
  join("party");
  assert.equal(threads.length, 4);
});

test("whoever starts a match chooses its map, and those who join it are told which", () => {
  const { threads, join } = matches();
  join("party", "Kari N.", true, "czest1dm");
  const { connection } = join("party", "Ola N.", true, "slimefac");
  threads[0].emit("message", { seat: 2, ready: true });
  assert.equal(connection.got[0].map, "czest1dm");
  join("party", "Per P.", false, "slimefac");
  // One there isn't is the first there is, whatever it's called.
  for (const map of [undefined, "../server", 7, "q3dm17"]) join("party", "Per P.", false, map);
  assert.deepEqual(threads.map((thread) => thread.map), ["czest1dm", "slimefac", ...Array(4).fill("aggressor")]);
});

test("everyone in a match has a name of their own, in letters the game has", async () => {
  const { threads, join } = matches();
  const names = ["En gjest", "En gjest", "En gjest", "Åse Bjørnstad", "王**", undefined];
  const players = names.map((name) => join("party", name));
  assert.deepEqual(threads[0].heard.map(({ name }) => name), [
    "En gjest", "En gjest (2)", "En gjest (3)", "Ase Bjornstad", "Guest 5", "Guest 6",
  ]);
  // The list at the end is the page's, which has them all.
  threads[0].emit("message", { frags: [[4, 2], [5, 1]] });
  assert.deepEqual((await players[3].result).together.map(({ name }) => name), ["Åse Bjørnstad", "王**"]);

  assert.equal(plain("Łukasz Þór & Zoë O’Brien-Strauß"), "Lukasz Thor & Zoe O'Brien-Strauss");
  // What colours or ends a name in the game isn't a letter.
  for (const name of ["^1Kari", 'Kari"', "Kari\\name", "Kari;", "Kari%s", "Кари"]) assert.equal(plain(name), "", name);
});

test("a player's packets go to their match from their seat, and only theirs come back", () => {
  const { threads, join } = matches();
  const [first, second] = [join("party").connection, join("party").connection];
  const packet = new Uint8Array([1, 2, 3]);
  second.emit("message", packet);
  assert.deepEqual(threads[0].heard.at(-1), { seat: 2, packet });
  threads[0].emit("message", { seat: 1, ready: true });
  threads[0].emit("message", { seat: 1, packet });
  assert.deepEqual(first.got, [{ ready: true, name: "Guest 1", map: "aggressor" }, packet]);
  assert.deepEqual(second.got, []);
  // Someone whose connection can't keep up misses packets, and one who floods it is cut off.
  first.waiting = 1e6;
  threads[0].emit("message", { seat: 1, packet });
  assert.equal(first.got.length, 2);
  let cut = false;
  second.once("close", () => { cut = true; });
  for (let i = 0; i < 1100; i++) second.emit("message", packet);
  assert.ok(cut);
});

test("a match nobody's left in stops, and one that's well under way takes no more", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { threads, join } = matches();
  const [first, second] = [join("party"), join("party")];
  threads[0].emit("message", { began: true });
  first.connection.close();
  assert.equal(await first.result, undefined, "a round that's left has no result");
  assert.deepEqual(threads[0].heard.at(-1), { seat: 1 });
  assert.ok(!threads[0].stopped);
  second.connection.close();
  assert.ok(threads[0].stopped);

  const late = join("party");
  const now = performance.now();
  t.mock.method(performance, "now", () => now);
  threads[1].emit("message", { began: true });
  performance.now.mock.mockImplementation(() => now + 119_000);
  join("party");
  assert.equal(threads.length, 2);
  performance.now.mock.mockImplementation(() => now + 121_000);
  join("party");
  assert.equal(threads.length, 3);
  // One that never ends is stopped, and its rounds with it.
  t.mock.timers.tick(5 * 60 * 1000);
  await assert.rejects(late.result, /didn't end/);
  assert.ok(threads[1].stopped);
});

test("frags are a score alone, and shown to everyone together", async () => {
  const { threads, join } = matches();
  const [first, second, alone] = [join("party", "Kari N."), join("party", "Ola N."), join("party", "Per P.", false)];
  threads[0].emit("message", { frags: [[1, 3], [2, 5]] });
  const shown = (you) => ({
    together: [{ name: "Ola N.", frags: 5, you: you === 2 }, { name: "Kari N.", frags: 3, you: you === 1 }],
  });
  assert.deepEqual(await first.result, shown(1));
  assert.deepEqual(await second.result, shown(2));
  threads[1].emit("message", { frags: [[1, 4]] });
  assert.equal(await alone.result, 4);
  assert.ok(threads.every((thread) => thread.stopped));
});

test("only so many matches are played at once, and one that breaks ends its rounds alone", async () => {
  const { threads, join } = matches(2);
  const [first, other] = [join("party"), join("wedding")];
  assert.deepEqual(await join("party", "Kari N.", false).result, { error: "full" });
  assert.equal(join("party").connection.got.length, 0);
  assert.equal(threads.length, 2, "one that's there still has room");
  threads[0].emit("error", new Error("broken"));
  await assert.rejects(first.result, /broken/);
  threads[1].emit("message", { frags: [[1, 2]] });
  assert.deepEqual(await other.result, { together: [{ name: "Guest 1", frags: 2, you: true }] });
});

for (const { id: map } of MAPS) test(`a real match is up on ${map}, with its bots`, { skip: !built && "Arena isn't built" }, async () => {
  const connection = Object.assign(new EventEmitter(), { waiting: 0 });
  // Asked as any browser of Quake's servers would, until it answers: it may still be
  // loading its map.
  const ask = () => connection.emit("message", Buffer.from("\xff\xff\xff\xffgetstatus", "latin1"));
  let asking;
  const answer = new Promise((resolve) => {
    connection.send = (data) => {
      if (typeof data === "string") asking = setInterval(ask, 100);
      else resolve(Buffer.from(data).toString("latin1"));
    };
  });
  const result = play(connection, { event: null, name: null, asks: { map } });
  const status = await Promise.race([answer, result]);
  clearInterval(asking);
  assert.match(status, /statusResponse/);
  assert.ok(status.includes(`\\mapname\\${map}\\`), status);
  for (const bot of ["Penguin", "Skelebot", "Tony"]) assert.ok(status.includes(bot), bot);
  connection.emit("close");
  assert.equal(await result, undefined);
});
