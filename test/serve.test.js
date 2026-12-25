// The server as it's run, with the game built: what it gives a browser, and what it doesn't.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import { createInterface } from "node:readline";
import { test } from "node:test";

import { MAPS } from "../page/maps.js";
import { built } from "../server/arena.js";

const root = new URL("../", import.meta.url);

test("the page and the game are served once each, and nothing of the server's", { skip: !built && "Arena isn't built" }, async (t) => {
  const server = spawn(process.execPath, [new URL("server/serve.js", root).pathname], {
    env: { ...process.env, PORT: "0", INNBY_GAME_KEY_ARENA: "" },
    stdio: ["ignore", "pipe", "ignore"],
  });
  t.after(() => server.kill());
  let port;
  for await (const line of createInterface({ input: server.stdout })) {
    port = line.match(/^Arena on :(\d+)/)?.[1];
    if (port) break;
  }
  const get = (path, headers = {}) => fetch(`http://localhost:${port}${path}`, { headers });

  const page = await get("/");
  assert.equal(page.status, 200);
  assert.equal(await page.text(), await readFile(new URL("page/index.html", root), "utf8"));
  // All that the page and its script ask for is there.
  const files = ["style.css", "page.js", "client.js", "maps.js", "dist/ioquake3.js", "dist/ioquake3.wasm",
    "dist/arena.pk3", "dist/CREDITS.txt", "dist/COPYING.txt", "dist/source.tar.gz",
    ...MAPS.flatMap(({ id }) => [`maps/${id}.jpg`, `dist/maps/${id}.pk3`])];
  for (const file of files) {
    const answer = await fetch(`http://localhost:${port}/${file}`, { method: "HEAD" });
    assert.equal(answer.status, 200, file);
    assert.ok(Number(answer.headers.get("Content-Length")) > 0, file);
  }
  // A browser that has a file isn't sent it again.
  const etag = (await get("/dist/arena.pk3")).headers.get("ETag");
  assert.match(etag, /^"[\w-]{43}"$/);
  assert.equal((await get("/dist/arena.pk3", { "If-None-Match": etag })).status, 304);

  const hidden = ["/dist/server/server.pk3", `/dist/server/maps/${MAPS[0].id}.pk3`, "/dist/./server/ioq3ded.js",
    "/dist/%73erver/ioq3ded.js", "/server/serve.js", "/..%2fserver%2fserve.js", "/README.md", "/dist", "/api/play",
    "/api/scores/x"];
  for (const path of hidden) assert.equal((await get(path)).status, 404, path);
  assert.equal((await get("/api/scores")).status, 401);
  assert.equal(await (await get("/healthz")).text(), "ok");
});
