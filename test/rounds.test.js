// Rounds: whom the server lets play, and how one ends, at both ends.
import assert from "node:assert/strict";
import { EventEmitter, once } from "node:events";
import { createServer } from "node:http";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

import { connect } from "../page/client.js";
import { rounds } from "../server/rounds.js";

/** An Innby that knows the guest "kari", at the event "party", and keeps what it's sent. */
function innby() {
  const sent = [];
  return {
    sent,
    player: async (token, lang, named) => (
      token === "kari"
        ? { status: 200, body: { player: "k", event: "party", ...(named && { name: "Kari N." }) } }
        : { status: 401, body: {} }
    ),
    send: async (token, score, lang) => {
      sent.push([token, score, lang]);
      return { status: 200, body: { scores: [{ score }], yours: score } };
    },
  };
}

/** Serves rounds at /, and returns what opens one for someone. */
async function serve(t, ...game) {
  const { upgrade } = rounds(...game);
  const server = createServer();
  server.on("upgrade", (request, socket, head) => upgrade(request, socket, head, "play"));
  server.listen(0);
  await once(server, "listening");
  t.after(() => server.close());
  const url = `localhost:${server.address().port}/`;
  const open = async (hello) => {
    const socket = new WebSocket(`ws://${url}`);
    const said = [];
    socket.addEventListener("message", ({ data }) => said.push(JSON.parse(data)));
    const closed = once(socket, "close").then(() => said);
    await once(socket, "open");
    socket.send(typeof hello === "string" ? hello : JSON.stringify(hello));
    return { socket, said, closed };
  };
  return Object.assign(open, { url });
}

test("the score is the server's, and goes to Innby with the guest's token", async (t) => {
  const site = innby();
  const open = await serve(t, async (connection) => {
    // Whatever the page says of its score is only something it says.
    assert.equal((await once(connection, "message"))[0], '{"score":999}');
    return 7;
  }, site);
  const { socket, closed } = await open({ token: "kari", lang: "nb" });
  await sleep(20);
  socket.send('{"score":999}');
  assert.deepEqual(await closed, [{ score: 7, saved: true, scores: [{ score: 7 }], yours: 7 }]);
  assert.deepEqual(site.sent, [["kari", 7, "nb"]]);
});

test("only guests play, unless there's no key to ask Innby with", async (t) => {
  const play = async () => 7;
  const cases = [
    [[play, null], {}, { score: 7, saved: false }],
    [[play, null], { token: "kari" }, { score: 7, saved: false }],
    [[play, innby()], {}, { error: "guests only" }],
    [[play, innby()], { token: "ola" }, { error: "guests only" }],
    [[play, innby()], "hello", { error: "guests only" }],
    [[async () => undefined, innby()], { token: "kari" }, { error: "no score" }],
  ];
  for (const [game, hello, answer] of cases) {
    assert.deepEqual(await (await (await serve(t, ...game))(hello)).closed, [answer]);
  }
});

test("someone who comes back leaves the round they were in, and only so many play at once", async (t) => {
  const site = innby();
  // Each token is a player's, but "kari's other", which is Kari's too.
  site.player = async (token) => ({ status: 200, body: { player: token.split("'")[0], event: "party" } });
  const time = new EventEmitter();
  const open = await serve(t, (connection) => new Promise((resolve) => {
    time.once("over", () => resolve(3));
    connection.once("close", () => resolve());
  }), site, { most: 2 });
  const first = await open({ token: "kari" });
  const other = await open({ token: "ola" });
  await sleep(20);
  assert.deepEqual(await (await open({ token: "per" })).closed, [{ error: "full" }]);
  const again = await open({ token: "kari's other" });
  assert.deepEqual(await first.closed, [], "its page isn't told a score");
  time.emit("over");
  assert.equal((await again.closed)[0].score, 3);
  assert.equal((await other.closed)[0].score, 3);
  assert.deepEqual(site.sent.map(([token]) => token).sort(), ["kari's other", "ola"]);
});

test("a game knows the player's event, name and what they asked for, and may have no score to keep", async (t) => {
  const site = innby();
  const told = [];
  const play = async (connection, about) => {
    told.push(about);
    return { together: ["Guest 1"] };
  };
  const guests = await serve(t, play, site, { named: (asks) => asks.together });
  const hello = { token: "kari", lang: "nb", together: true };
  assert.deepEqual(await (await guests(hello)).closed, [{ together: ["Guest 1"] }]);
  // Who plays alone isn't named, even to the game.
  await (await guests({ token: "kari" })).closed;
  // With no key to ask with, everyone's at the same one.
  const anyone = await serve(t, play, null);
  await (await anyone({ together: true })).closed;
  assert.deepEqual(told, [
    { event: "party", name: "Kari N.", asks: { together: true } },
    { event: "party", name: undefined, asks: {} },
    { event: null, name: null, asks: { together: true } },
  ]);
  assert.deepEqual(site.sent, []);
});

test("a game that breaks, or an Innby that doesn't answer, ends the round and not the server", async (t) => {
  t.mock.method(console, "error", () => {});
  const broken = await serve(t, async () => { throw new Error("broken"); }, innby());
  assert.deepEqual(await (await broken({ token: "kari" })).closed, [{ error: "failed" }]);
  const site = { ...innby(), send: async () => { throw new Error("away"); } };
  const unkept = await serve(t, async () => 7, site);
  assert.deepEqual(await (await unkept({ token: "kari" })).closed, [{ score: 7, saved: false }]);
});

test("the page hears what the server says and sends, and when the connection is lost", async (t) => {
  t.after(() => { delete globalThis.location; });
  const hear = async (play, options) => {
    const open = await serve(t, play, innby());
    globalThis.location = { href: `http://${open.url}#part` };
    const packets = [];
    const said = await new Promise((resolve) => {
      const all = [];
      const socket = connect({ token: "kari", lang: "nb" }, (words) => {
        all.push(words);
        if (words.ready) socket.send("on with it");
      }, { packet: (packet) => packets.push(...packet), ...options });
      socket.addEventListener("close", () => setTimeout(resolve, 0, all));
    });
    return [said, packets];
  };
  assert.deepEqual(await hear(async (connection) => {
    connection.send(new Uint8Array([1, 2, 3]));
    connection.send('{"ready":true}');
    assert.equal((await once(connection, "message"))[0], "on with it");
    return 0;
  }), [[{ ready: true }, { score: 0, saved: true, scores: [{ score: 0 }], yours: 0 }], [1, 2, 3]]);
  assert.deepEqual(await hear(async (connection) => connection.close()), [[{ error: "lost" }], []]);
  assert.deepEqual(
    await hear(async (connection, { asks }) => ({ together: asks }), { asks: { friends: 2, token: "ola" } }),
    [[{ together: { friends: 2 } }], []],
    "what the game asks for is beside who's playing, and never instead",
  );
});
