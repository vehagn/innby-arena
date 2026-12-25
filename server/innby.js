// Innby's internal API, which takes scores from games' servers alone and tells them whose
// a guest's token is. It's described in Innby's docs/games.md.

import { readFile } from "node:fs/promises";
import { join } from "node:path";

/**
 * A game's key, from `innby game-key {id}`: in INNBY_GAME_KEY_{ID}, or in the file named by
 * the game's id in the folder INNBY_GAME_KEYS_DIR, where `innby game-key --dir` puts it.
 * Undefined with neither variable.
 */
export async function gameKey(game, env = process.env) {
  const key = env[`INNBY_GAME_KEY_${game.toUpperCase()}`];
  if (key || !env.INNBY_GAME_KEYS_DIR) return key || undefined;
  // Without a key anyone may play, so a missing one stops the server instead.
  const file = join(env.INNBY_GAME_KEYS_DIR, game);
  const found = (await readFile(file, "utf8")).trim();
  if (!found) throw new Error(`${file} is empty`);
  return found;
}

export class Innby {
  /** Where it is, such as http://innby-internal:8083, the game's id there, and its key. */
  constructor(url, game, key) {
    this.url = url.replace(/\/$/, "");
    this.game = game;
    this.key = key;
  }

  /** Sends a score, and answers Innby's status and high score table. */
  send(token, score, lang) {
    return this.#call("POST", "scores", token, { lang }, { score });
  }

  /** The guest's event's high score table. */
  table(token, lang) {
    return this.#call("GET", "scores", token, { lang });
  }

  /**
   * Whose token it is: `{player, event}`, an id of theirs and one of their event. If
   * they're to be `named`, also what the others there may see them called, `name`, in the
   * language given.
   */
  player(token, lang, named = false) {
    return this.#call("GET", "player", token, { lang, ...(named && { name: true }) });
  }

  async #call(method, what, token, { lang, ...more }, body) {
    const query = new URLSearchParams({ lang: lang || "en", ...more });
    const response = await fetch(`${this.url}/internal/games/${this.game}/${what}?${query}`, {
      method,
      headers: {
        Authorization: `Bearer ${this.key}`,
        "Innby-Token": token,
        "Content-Type": "application/json",
      },
      body: body && JSON.stringify(body),
    });
    const text = await response.text();
    return { status: response.status, body: response.ok ? JSON.parse(text) : { error: text } };
  }
}
