// The API the page calls, under api/: the event's high scores, and the rounds, each a
// WebSocket, api/play. A round goes:
//   1. The page opens the connection, and says who's playing: {token, lang}, with whatever
//      else it asks for. That's in a message rather than the address, so the token doesn't
//      reach any log.
//   2. The server plays the round with it, over that connection, and works the score out.
//   3. It sends the score to Innby, and the page the score and the table.
import { accept } from "./websocket.js";

/** How long a page has to say who's playing. */
const HELLO_MS = 10_000;

/**
 * The API, with `play(connection, {event, name, asks})` to play a round: it resolves to the
 * score, to an object for the page when there's no score to keep, or to nothing when the
 * round doesn't count. The page then gets `{score, saved, …}` with Innby's table, the
 * object, or `{error}`.
 *
 * There are at most `most` rounds at once, and one for each player, who has to be a guest
 * Innby knows, unless there's no key to ask it with. `event` is their event, the same for all
 * its guests. `asks` is what the page said along with who's playing, and where `named(asks)`
 * says so, `name` is what the others there may see them called.
 */
export function rounds(play, innby, { most = 1000, named = () => false } = {}) {
  const playing = new Map();

  async function round(connection, who, asks) {
    let player = connection;
    let [event, name] = [null, null];
    if (innby) {
      const known = who.token ? await innby.player(who.token, who.lang, named(asks)) : { status: 401 };
      if (known.status !== 200) return { error: "guests only" };
      ({ player, event, name } = known.body);
    }
    // Someone who's come back, as by loading the page again, is done with the round they left.
    playing.get(player)?.close();
    if (playing.size >= most) return { error: "full" };
    if (connection.closed) return {};
    playing.set(player, connection);
    connection.once("close", () => {
      if (playing.get(player) === connection) playing.delete(player);
    });
    const score = await play(connection, { event, name, asks });
    if (score === undefined || connection.closed) return { error: "no score" };
    if (typeof score === "object") return score;
    if (!innby) return { score, saved: false };
    try {
      const kept = await innby.send(who.token, score, who.lang);
      return { score, saved: kept.status === 200, ...kept.body };
    } catch (error) {
      console.error(error);
      return { score, saved: false };
    }
  }

  return {
    /** Answers a request it handles, and returns false for one it doesn't. */
    async request(request, response, path) {
      if (request.method !== "GET" || path !== "scores") return false;
      const token = request.headers.authorization?.replace(/^Bearer /, "");
      const lang = new URL(request.url, "http://game").searchParams.get("lang");
      const { status, body } = token && innby
        ? await innby.table(token, lang)
        : { status: 401, body: { error: "no token" } };
      response.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
      response.end(JSON.stringify(body));
      return true;
    },
    /** The same for one to upgrade to a WebSocket. */
    upgrade(request, socket, head, path) {
      if (path !== "play") return false;
      const connection = accept(request, socket, head);
      if (!connection) return true;
      const late = setTimeout(() => connection.close(1008), HELLO_MS);
      connection.once("close", () => clearTimeout(late));
      connection.once("message", async (hello) => {
        clearTimeout(late);
        const { token, lang, ...asks } = parse(hello) ?? {};
        const result = await round(connection, { token: token && String(token), lang }, asks).catch((error) => {
          console.error(error);
          return { error: "failed" };
        });
        connection.send(JSON.stringify(result));
        connection.close();
      });
      return true;
    },
  };
}

function parse(text) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
