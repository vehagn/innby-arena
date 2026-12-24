// Arena's rounds, on the server. Each is a match, in a thread of its own (match.js), which
// runs the game, moves everyone in it and counts the frags. This says who plays in which,
// and passes packets between it and the guests' browsers. All a browser gets to say is what
// its player does, so there's no score for it to make up. See README.md.
//
// A guest plays the bots alone, for a score, or together with others at their event, for
// the fun of it: in a match with friends, frags are theirs to give away. Whoever starts a
// match chooses its map, and those who join it play there.
import { existsSync } from "node:fs";
import { Worker } from "node:worker_threads";

import { MAPS } from "../page/maps.js";

/** Matches at once: each takes about 90 MB, and under a tenth of a processor's core with eight guests. */
const MOST_MATCHES = Number(process.env.ARENA_MATCHES || 8);
/** Guests in one, as every map and match.cfg have room for. */
const MOST_GUESTS = 8;

export const limits = {
  most: MOST_MATCHES * MOST_GUESTS,
  // Only of those who play together, which the page says before they do.
  named: (asks) => asks.together === true,
};

/** Longer than any match lasts once it's begun. */
const LONGEST_MS = 4 * 60 * 1000;
/** How far into a match someone may still join it: what's left should be worth it. */
const JOIN_BEFORE_MS = 2 * 60 * 1000;
/** The seats a match can number, and so how often it may be joined. */
const MOST_SEATS = 250;
/** More packets a second than a player sends, and how many may come at once. */
const PACKETS_A_SECOND = 200;
const PACKETS_AT_ONCE = 1000;
/** Bytes that may wait to be sent: a browser that's behind misses a packet, as it would on UDP. */
const MOST_WAITING = 64 * 1024;

/** Letters that aren't one of the game's with an accent. */
const LETTERS = { æ: "ae", Æ: "Ae", ø: "o", Ø: "O", œ: "oe", Œ: "Oe", ß: "ss", đ: "d", Đ: "D", ð: "d", Ð: "D", ł: "l", Ł: "L", þ: "th", Þ: "Th", ı: "i", "’": "'" };

/** A name in the letters the game has, which are plain ASCII, or "" if it can't be. */
export function plain(name) {
  const text = name.replace(/[^ -~]/g, (letter) => LETTERS[letter] ?? letter).normalize("NFD").replace(/\p{M}/gu, "");
  return /^[\w .,'()&*-]+$/.test(text) ? text : "";
}

/** One match, from its first guest to its last. */
class Match {
  #thread;
  #matches;
  #map;
  #event;
  #together;
  /** Who's in it, by seat: their connection and name, and what settles their round. */
  #guests = new Map();
  #seats = 0;
  #began = null;
  #late = null;

  constructor(thread, matches, { map, event, together }) {
    this.#thread = thread;
    this.#matches = matches;
    this.#map = map;
    this.#event = event;
    this.#together = together;
    matches.add(this);
    thread.on("message", (said) => this.#hear(said));
    // By itself when there's nobody left, or else in error, which every round in it ends with.
    thread.once("error", (error) => this.#stop(error));
    thread.once("exit", (code) => this.#stop(new Error(`the match stopped with ${code}`)));
  }

  /** Whether someone from this event may join it. */
  open(event, now = performance.now()) {
    return this.#together && this.#event === event && this.#guests.size < MOST_GUESTS &&
      this.#seats < MOST_SEATS && (this.#began === null || now - this.#began < JOIN_BEFORE_MS);
  }

  /** Plays it with this guest, and resolves to how it went for them. */
  play(connection, name) {
    this.#seats += 1;
    const seat = this.#seats;
    const called = this.#call(name, seat);
    const from = performance.now();
    let packets = 0;
    connection.on("message", (packet) => {
      packets += 1;
      const most = PACKETS_AT_ONCE + (PACKETS_A_SECOND * (performance.now() - from)) / 1000;
      if (typeof packet === "string" || packets > most) connection.close(1008);
      else this.#thread.postMessage({ seat, packet });
    });
    connection.once("close", () => this.#leave(seat));
    return new Promise((resolve, reject) => {
      this.#guests.set(seat, { connection, name: called, resolve, reject });
      this.#thread.postMessage({ seat, name: plain(called) || `Guest ${seat}` });
    });
  }

  /**
   * What a guest is called in it: their name as others at the event may see it, told from
   * another who has the same, as everyone who isn't on the guest list does.
   */
  #call(name, seat) {
    if (!this.#together) return "You";
    if (!name) return `Guest ${seat}`;
    const taken = new Set([...this.#guests.values()].map((guest) => guest.name));
    let called = name;
    for (let n = 2; taken.has(called); n++) called = `${name} (${n})`;
    return called;
  }

  #hear({ seat, packet, ready, gone, began, frags }) {
    const { connection, name } = this.#guests.get(seat) ?? {};
    if (packet) {
      if (connection && connection.waiting < MOST_WAITING) connection.send(packet);
    } else if (ready) {
      connection?.send(JSON.stringify({ ready: true, name, map: this.#map }));
    } else if (gone) {
      this.#leave(seat);
    } else if (began) {
      this.#began = performance.now();
      this.#late = setTimeout(() => this.#stop(new Error("the match didn't end")), LONGEST_MS);
    } else {
      this.#end(frags);
    }
  }

  /** The end of a round that doesn't count, and with its last guest, of the match. */
  #leave(seat) {
    const guest = this.#guests.get(seat);
    if (!guest) return;
    this.#guests.delete(seat);
    guest.resolve();
    this.#thread.postMessage({ seat });
    if (this.#guests.size === 0) this.#stop();
  }

  /** The time is up: alone, a guest's frags are their score, and together, everyone's are shown. */
  #end(frags) {
    const order = frags.filter(([seat]) => this.#guests.has(seat)).sort(([, a], [, b]) => b - a);
    for (const [seat, count] of order) {
      const together = order.map(([other, count]) => (
        { name: this.#guests.get(other).name, frags: count, you: other === seat }
      ));
      this.#guests.get(seat).resolve(this.#together ? { together } : count);
    }
    this.#stop();
  }

  #stop(error) {
    clearTimeout(this.#late);
    this.#matches.delete(this);
    // Those whose round is settled already hear nothing of it.
    for (const { reject } of this.#guests.values()) reject(error ?? new Error("the match stopped"));
    this.#guests.clear();
    this.#thread.terminate();
  }
}

/** What plays the rounds, each match in a thread that `start(map)` makes. */
export function arena(start, most = MOST_MATCHES) {
  const matches = new Set();
  return async (connection, { event, name, asks }) => {
    const together = asks.together === true;
    let match = together && [...matches].find((match) => match.open(event));
    if (!match) {
      if (matches.size >= most) return { error: "full" };
      const { id: map } = MAPS.find(({ id }) => id === asks.map) ?? MAPS[0];
      match = new Match(start(map), matches, { map, event, together });
    }
    return match.play(connection, name);
  };
}

export const play = arena((map) => new Worker(new URL("match.js", import.meta.url), {
  workerData: { map },
  // Nothing of this process's environment, where the game's key is.
  env: {},
  resourceLimits: { maxOldGenerationSizeMb: 64 },
}));

/** Whether the game has been built, without which there's nothing to play. */
export const built = existsSync(new URL("../dist/server/ioq3ded.js", import.meta.url));
