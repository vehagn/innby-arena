// What's asked of Innby, as its docs/games.md has it: the one thing the two share.
import assert from "node:assert/strict";
import { once } from "node:events";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { Innby, gameKey } from "../server/innby.js";

test("Innby is asked with the game's key and the guest's token, and for a name only when it's to be seen", async (t) => {
  const asked = [];
  const server = createServer(async (request, response) => {
    let body = "";
    for await (const part of request) body += part;
    const { authorization, "innby-token": token } = request.headers;
    asked.push([request.method, request.url, authorization, token, body]);
    response.writeHead(token === "kari" ? 200 : 401);
    response.end(token === "kari" ? '{"scores":[]}' : "no such token");
  });
  server.listen(0);
  await once(server, "listening");
  t.after(() => server.close());

  const innby = new Innby(`http://localhost:${server.address().port}/`, "arena", "key");
  assert.deepEqual(await innby.send("kari", 7, "nb"), { status: 200, body: { scores: [] } });
  await innby.table("kari");
  await innby.player("kari", "nb");
  await innby.player("kari", "nb", true);
  assert.deepEqual(await innby.table("ola", "en"), { status: 401, body: { error: "no such token" } });
  assert.deepEqual(asked, [
    ["POST", "/internal/games/arena/scores?lang=nb", "Bearer key", "kari", '{"score":7}'],
    ["GET", "/internal/games/arena/scores?lang=en", "Bearer key", "kari", ""],
    ["GET", "/internal/games/arena/player?lang=nb", "Bearer key", "kari", ""],
    ["GET", "/internal/games/arena/player?lang=nb&name=true", "Bearer key", "kari", ""],
    ["GET", "/internal/games/arena/scores?lang=en", "Bearer key", "ola", ""],
  ]);
});

test("the key is in its variable, or in its file, which has to be there", async (t) => {
  const folder = await mkdtemp(join(tmpdir(), "keys-"));
  t.after(() => rm(folder, { recursive: true }));
  const files = { INNBY_GAME_KEYS_DIR: folder };
  // Without a key anyone may play, so that's only when neither is set.
  assert.equal(await gameKey("arena", {}), undefined);
  assert.equal(await gameKey("arena", { INNBY_GAME_KEY_ARENA: "" }), undefined);
  await assert.rejects(gameKey("arena", files), { code: "ENOENT" });
  await writeFile(join(folder, "arena"), "\n");
  await assert.rejects(gameKey("arena", files), /arena is empty/);
  await writeFile(join(folder, "arena"), "from-the-file");
  assert.equal(await gameKey("arena", files), "from-the-file");
  assert.equal(await gameKey("arena", { ...files, INNBY_GAME_KEY_ARENA: "its-own" }), "its-own");
});
