// Serves Arena, in plain Node with no packages: the page at /, the game it downloads at
// /dist/, and the API at /api/ (rounds.js), whose matches run here (arena.js).
//
//   PORT                   where to listen (8084)
//   INNBY_INTERNAL_URL     Innby's internal API, which takes the scores
//                          (http://localhost:8083; in a cluster, its internal Service)
//   INNBY_GAME_KEY_ARENA   the game's key, from `innby game-key arena`; without it, anyone
//                          may play, and no scores are kept
//   INNBY_GAME_KEYS_DIR    or a folder with the key in a file, `arena`, as
//                          `innby game-key --dir` writes it
//   ARENA_MATCHES          how many matches there are at once (8), at about 90 MB each
//
// Put a proxy in front for HTTPS.
import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, join, normalize, sep } from "node:path";
import { pipeline } from "node:stream/promises";
import { fileURLToPath } from "node:url";

import { built, limits, play } from "./arena.js";
import { Innby, gameKey } from "./innby.js";
import { rounds } from "./rounds.js";

if (!built) {
  console.error("Arena isn't built: `just build` makes dist/, which has the game");
  process.exit(1);
}

const root = fileURLToPath(new URL("..", import.meta.url));
const port = Number(process.env.PORT || 8084);
const key = await gameKey("arena");
if (!key) console.warn("no INNBY_GAME_KEY_ARENA, so anyone may play, and no scores are kept");
const innby = key ? new Innby(process.env.INNBY_INTERNAL_URL || "http://localhost:8083", "arena", key) : null;
const api = rounds(play, innby, limits);

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".wasm": "application/wasm",
  ".pk3": "application/octet-stream",
  ".jpg": "image/jpeg",
  // What the GPL asks to go with the game.
  ".txt": "text/plain; charset=utf-8",
  ".gz": "application/gzip",
};

// Everything from here, and nothing from anywhere else.
const policy = [
  "default-src 'self'",
  "script-src 'self' 'wasm-unsafe-eval'",
  "frame-ancestors 'none'",
  "base-uri 'none'",
].join("; ");

/** The file at a path: the page's own, or the browser's part of the game. */
function find(path) {
  const file = normalize(decodeURIComponent(path === "/" ? "/index.html" : path));
  // The server's part has nothing a browser needs.
  if (file.startsWith(join(sep, "dist", "server"))) return null;
  return file.startsWith(join(sep, "dist", sep)) ? join(root, file) : join(root, "page", file);
}

// What a browser that has a file already asks by, so 30 MB download once. It's from what's
// in the file: in the image, every file has the same date.
const tags = new Map();
async function tag(file, { size, mtimeMs }) {
  const version = `${file} ${size} ${mtimeMs}`;
  if (!tags.has(version)) {
    const hash = createHash("sha256");
    await pipeline(createReadStream(file), hash);
    tags.set(version, `"${hash.digest("base64url")}"`);
  }
  return tags.get(version);
}

const server = createServer(async (request, response) => {
  response.setHeader("Content-Security-Policy", policy);
  response.setHeader("Referrer-Policy", "no-referrer");
  response.setHeader("X-Content-Type-Options", "nosniff");
  try {
    const path = new URL(request.url, "http://game").pathname;
    // For the kubelet's probes.
    if (path === "/healthz") {
      response.writeHead(200, { "Content-Type": "text/plain" }).end("ok");
      return;
    }
    if (path.startsWith("/api/")) {
      if (await api.request(request, response, path.slice(5))) return;
      response.writeHead(404).end();
      return;
    }
    if (request.method !== "GET" && request.method !== "HEAD") {
      response.writeHead(405).end();
      return;
    }
    const file = find(path);
    const type = file && TYPES[extname(file)];
    const info = type && await stat(file).catch(() => null);
    if (!info?.isFile()) {
      response.writeHead(404).end();
      return;
    }
    const etag = await tag(file, info);
    response.setHeader("Cache-Control", "no-cache");
    response.setHeader("ETag", etag);
    if (request.headers["if-none-match"]?.includes(etag)) {
      response.writeHead(304).end();
      return;
    }
    response.writeHead(200, { "Content-Type": type, "Content-Length": info.size });
    if (request.method === "HEAD") response.end();
    else createReadStream(file).pipe(response);
  } catch (error) {
    console.error(error);
    if (!response.headersSent) response.writeHead(500);
    response.end();
  }
});
server.on("upgrade", (request, socket, head) => {
  // Node leaves the socket to us from here, its errors too.
  socket.on("error", () => socket.destroy());
  const [, path] = request.url.match(/^\/api\/([a-z]+)$/) ?? [];
  if (!api.upgrade(request, socket, head, path)) {
    socket.end("HTTP/1.1 404 Not Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n");
  }
});
server.listen(port, () => console.log(`Arena on :${server.address().port}`));
