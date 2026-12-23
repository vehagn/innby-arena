// What the page needs of Innby and of its own server: the guest's token from the address,
// the way back to the event, a round's connection, and the high score table. What a game may
// ask of Innby is in its docs/games.md.

/**
 * The guest's score token and language, from the fragment Innby's link put them in.
 * They're taken out of the address bar, so a bookmark or a link to this page doesn't
 * carry the token. Without one, the game plays without keeping the score.
 */
export function guest() {
  const params = new URLSearchParams(location.hash.slice(1));
  // That the player came from Innby is kept with this page's place in the history, so
  // `wayBack` still knows it after a reload.
  if (location.hash) {
    history.replaceState({ fromInnby: params.has("token") }, "", location.pathname + location.search);
  }
  return { token: params.get("token"), lang: params.get("lang") || "en" };
}

/**
 * Shows the button back to the event, to a player who came from it; call `guest` first.
 * The page they came from has the guest's personal link for an address, which a game is
 * never told, so the button goes back in the browser's history, which needn't tell it.
 * Without anything to go back to, as when the game was opened directly or in a tab of its
 * own, the button stays hidden.
 */
export function wayBack(button) {
  button.hidden = !(history.state?.fromInnby && history.length > 1);
  button.addEventListener("click", () => history.back());
}

/**
 * Opens a connection for one round, which is played on the server, and says who's playing,
 * with whatever else the page `asks` for. `hear(said)` gets what the server says,
 * with how the round went last of all: `{score, …}`, `{together}` or `{error}`, which is
 * "lost" if the connection ends before that. `packet(bytes)` gets the bytes it sends.
 * Returns the WebSocket, to answer on.
 */
export function connect(who, hear, { packet = () => {}, asks = {} } = {}) {
  const socket = new WebSocket(new URL("api/play", location.href).href.replace(/^http/, "ws"));
  let ended = false;
  socket.binaryType = "arraybuffer";
  socket.addEventListener("open", () => socket.send(JSON.stringify({ ...asks, token: who.token, lang: who.lang })));
  socket.addEventListener("message", ({ data }) => {
    if (typeof data !== "string") return packet(new Uint8Array(data));
    const said = JSON.parse(data);
    ended ||= ["score", "together", "error"].some((last) => last in said);
    hear(said);
  });
  socket.addEventListener("close", () => {
    if (!ended) hear({ error: "lost" });
  });
  return socket;
}

/** The event's high score table, for a guest with a token. */
export async function scores(who) {
  if (!who.token) return null;
  const answer = await fetch(`api/scores?lang=${encodeURIComponent(who.lang)}`, {
    headers: { Authorization: `Bearer ${who.token}` },
  });
  return answer.ok ? answer.json() : null;
}

/**
 * Shows a high score table in a <table>'s <tbody>, or why there isn't one in `note`.
 */
export function showScores(body, note, table, who) {
  body.replaceChildren();
  if (!who.token) {
    note.textContent = "Open this game from your invitation's page to keep your score.";
    return;
  }
  if (!table || table.scores.length === 0) {
    note.textContent = table ? "No scores yet." : "The high scores couldn't be loaded.";
    return;
  }
  note.textContent = "";
  table.scores.forEach((line, i) => {
    const row = body.insertRow();
    if (line.you) row.className = "you";
    for (const text of [i + 1, line.name + (line.you ? " (you)" : ""), line.shown]) {
      row.insertCell().textContent = text;
    }
  });
}
