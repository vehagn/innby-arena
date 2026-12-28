// Arena's page: downloads the engine and its data when asked to, joins a match with it, on
// the map the player chose or the one that match is on already, and covers the picture
// whenever it isn't being played: before a match, when the player has let go of the mouse
// or left the touch screen's controls (touch.js), and after. The match is on the server
// (server/arena.js), which counts the frags; the engine here draws it, and says what the
// player does. build/engine.patch gives this page the few calls it needs. See README.md.
import { connect, guest, scores, showScores, wayBack } from "./client.js";
import { MAPS } from "./maps.js";
import { thumbs } from "./touch.js";

const $ = (id) => document.getElementById(id);
const [stage, canvas, cover, start, together] = ["stage", "canvas", "cover", "start", "together"].map($);

const who = guest();
wayBack($("back"));

// Where the page is: "idle" until asked to load, "loading", "ready" for a match, "asking"
// for one and getting its map, "joining" it, "playing", or "away" from it while it goes on,
// since it isn't this page's to pause.
let state = "idle";
let files = null;
let engine = null;
let match = null;
// Whether the player asked to play with others at the event, or alone, for a score.
let others = false;
// The maps downloaded so far, by id: each only once it's to be played on.
const maps = new Map();
// What came from the server for the engine, which takes it a frame at a time.
const received = [];
// How far the engine has come into the match (Innby_Step in build/engine.patch), and what it
// said went wrong, if anything did.
let step = 0;
let trouble = "";

// Why there's no match, or no score from one, as the server puts it.
const REASONS = {
  "guests only": "Open this game from your invitation's page to play.",
  full: "Every match is taken. Try again in a few minutes.",
  lost: "The connection to the match was lost.",
  late: "The game took too long to start. Try again.",
};

// When the browser has taken WebGL back, and how long it has to give it again.
const TAKEN = "The browser took back what it draws with. If it does so again, reload the page.";
const RESTORE_MS = 5_000;

// What it's doing while the player waits for the match, by the engine's step into it.
const STEPS = ["Starting the game", "Asking to join", "Loading the map", "Drawing the first picture"];

// What a guest is to know before they play together. Innby's privacy notice leaves it to
// this page, so it's in each of the languages that one's in.
const NAMES = {
  en: 'Choose "Play together", and the others in the match see your name as on the guest list, or "a guest" if you aren\'t on it.',
  nb: "Velger du «Play together», ser de andre i kampen navnet ditt slik det står på gjestelisten, eller «en gjest» hvis du ikke står der.",
  nn: "Vel du «Play together», ser dei andre i kampen namnet ditt slik det står på gjestelista, eller «ein gjest» viss du ikkje står der.",
  "zh-hans": "如果选择“Play together”，同一场比赛中的其他宾客会看到你的名字，与宾客名单上相同；如果你不在名单上，则显示为“一位宾客”。",
  "zh-hant": "如果選擇「Play together」，同一場比賽中的其他賓客會看到你的名字，與賓客名單上相同；如果你不在名單上，則顯示為「一位賓客」。",
};
const names = $("names");
names.lang = Object.hasOwn(NAMES, who.lang) ? who.lang : "en";
names.textContent = NAMES[names.lang];

$("maps").append(...MAPS.map(({ id, name, size }, i) => {
  const [label, input, picture, title, about] = ["label", "input", "img", "strong", "span"].map((tag) => document.createElement(tag));
  Object.assign(input, { type: "radio", name: "map", value: id, checked: i === 0 });
  Object.assign(picture, { src: `maps/${id}.jpg`, alt: "", width: 480, height: 270 });
  title.textContent = name;
  about.textContent = size;
  label.append(input, picture, title, about);
  return label;
}));
const chosen = () => document.querySelector("input[name=map]:checked").value;

// The engine asks for the mouse too, on whichever click comes first, and lets go of it while
// it loads. Only this page does either, so that having it always means a match.
const lockMouse = canvas.requestPointerLock?.bind(canvas);
const freeMouse = document.exitPointerLock?.bind(document);
canvas.requestPointerLock = () => Promise.resolve();
document.exitPointerLock = () => {};

// The page asks for WebGL once, as it opens and as the engine would, and the engine is handed
// what came. Safari on an iPhone gave it to the page as it opened, but refused it to the engine
// once a match began.
let refused = "";
canvas.addEventListener("webglcontextcreationerror", ({ statusMessage }) => { refused ||= statusMessage; });
const gl = canvas.getContext("webgl2", { alpha: false, depth: true, stencil: true, antialias: false });
canvas.getContext = () => gl;
// The browser may take it back, as when the phone is put away for a while, and with it all that
// the engine had drawn with, so the next match takes a new engine. It gives it again only to
// a page that asks it to.
canvas.addEventListener("webglcontextlost", (event) => {
  event.preventDefault();
  if (!engine) return;
  trouble = TAKEN;
  engine._Innby_Mute(1);
  engine._Innby_Rest(1);
  stopped();
});

/** Waits until there's WebGL to draw with, if the browser has taken it back. */
async function drawable() {
  for (let waited = 0; gl.isContextLost(); waited += 100) {
    if (waited >= RESTORE_MS) {
      trouble = TAKEN;
      throw new Error(TAKEN);
    }
    await new Promise((done) => setTimeout(done, 100));
  }
}

// Whether it's played by touch: where there's no mouse, or the browser doesn't lend it to a
// page, and otherwise if a finger is what chose to play.
let touch = !lockMouse || !matchMedia("(any-pointer: fine)").matches;
addEventListener("pointerdown", ({ pointerType }) => {
  if (lockMouse && ["ready", "away"].includes(state)) touch = pointerType === "touch";
}, true);

const letGo = thumbs($("pad"), $("stick"), {
  walk: (forward, right) => engine._Innby_Walk(forward, right),
  look: (right, down) => engine._Innby_Look(right, down),
  press: (key, down) => engine._Innby_Press(key, down),
});

function show(next, message, button) {
  state = next;
  $("status").textContent = message;
  start.hidden = !button;
  start.textContent = button || "";
  together.hidden = names.hidden = next !== "ready";
  $("standings").replaceChildren();
  $("step").textContent = "";
  $("busy").hidden = !["asking", "joining"].includes(next);
  $("settings").hidden = !["ready", "away"].includes(next);
  $("progress").hidden = next !== "loading";
  $("maps").disabled = !["idle", "ready"].includes(next);
  cover.hidden = next === "playing";
  $("full").hidden = touch;
  $("pad").hidden = $("leave").hidden = !touch || next !== "playing";
  if (next !== "playing") letGo();
  // A phone has no room for the page around a match.
  stage.classList.toggle("whole", touch && ["asking", "joining", "playing"].includes(next));
  fill();
}

/**
 * Takes the whole screen for a match played by touch, on its side, and gives it back after.
 * Where a page may not, as on an iPhone, it still has all of the browser's window.
 */
async function fill() {
  const whole = stage.classList.contains("whole");
  if (!touch || whole === Boolean(document.fullscreenElement)) return;
  try {
    if (!whole) await document.exitFullscreen();
    else await stage.requestFullscreen({ navigationUI: "hide" });
    if (whole) await screen.orientation.lock("landscape");
  } catch {
    // It's played as it is.
  }
}

/** Downloads a file, telling how far it's come, from 0 to 1. */
async function download(url, progress = () => {}) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const size = Number(response.headers.get("Content-Length"));
  const parts = [];
  let got = 0;
  for (const reader = response.body.getReader(); ; ) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    got += value.length;
    if (size) progress(Math.min(got / size, 1));
  }
  return new Uint8Array(await new Blob(parts).arrayBuffer());
}

const progress = (part) => { $("progress").value = part; };

/** Downloads a map, unless it's here already. */
async function fetchMap(id, progress) {
  if (!maps.has(id)) maps.set(id, await download(`dist/maps/${id}.pk3`, progress));
}

async function load() {
  show("loading", "Downloading…");
  const [{ default: ioquake3 }, wasm, data] = await Promise.all([
    import("./dist/ioquake3.js"),
    download("dist/ioquake3.wasm"),
    download("dist/arena.pk3", progress),
    fetchMap(chosen()),
  ]);
  files = { ioquake3, wasm, data };
  show("ready", "Ready?", "Play alone");
}

/** Says what it's doing, once the browser has shown it: the engine leaves it no time to later. */
function doing(what) {
  $("step").textContent = `${what}…`;
  return new Promise((shown) => requestAnimationFrame(() => setTimeout(shown)));
}

/** Puts a map among the engine's files, which it looks through again for every match. */
function give(FS, id) {
  FS.writeFile(`/baseoa/${id}.pk3`, maps.get(id), { canOwn: true });
}

/** Starts the engine, which joins the match as soon as it's up. */
async function startEngine(map) {
  await drawable();
  const { ioquake3, wasm, data } = files;
  files = null;
  // As sharp as the screen, but no more than the machine needs to draw at a good pace.
  // A phone's screen is sharper than its size calls for, and it draws more slowly.
  const width = Math.min(Math.round(stage.clientWidth * devicePixelRatio), touch ? 1280 : 1920);
  const settings = {
    com_basegame: "baseoa",
    net_enabled: 0,
    sv_pure: 0,
    r_fullscreen: 0,
    // Its textures at their full size, and brighter: it was drawn for screens that glowed.
    r_picmip: 0,
    r_gamma: 1.3,
    r_mode: -1,
    r_customwidth: width,
    r_customheight: Math.round((width * 9) / 16),
    sensitivity: $("speed").value,
  };
  let gone = false;
  const started = await ioquake3({
    canvas,
    arguments: [
      ...Object.entries(settings).flatMap(([name, value]) => ["+set", name, String(value)]),
      "+exec", "player.cfg", "+connect", "match",
    ],
    received,
    send: (_, packet) => { if (match?.readyState === WebSocket.OPEN) match.send(packet); },
    wasmBinary: wasm,
    print: () => {},
    printErr: (line) => {
      console.debug(line);
      // The first is why, and any others come of it.
      if (line.startsWith("ERROR: ")) trouble ||= line.slice(7);
    },
    onExit: () => {
      gone = true;
      stopped();
    },
    // Its files live in memory, so it leaves nothing behind on the guest's device.
    preRun: [({ FS }) => {
      FS.mkdirTree("/baseoa");
      FS.writeFile("/baseoa/arena.pk3", data);
      give(FS, map);
    }],
  });
  if (gone) return;
  engine = started;
  // It wasn't there to hear that the mouse was locked.
  document.dispatchEvent(new Event("pointerlockchange"));
}

/** Joins a match, which the server starts the clock of once somebody's in it. */
function join() {
  show("asking", "Joining the match…");
  received.length = 0;
  trouble = "";
  const socket = connect(who, async (said) => {
    if (match !== socket) return;
    if (!said.ready) {
      end(said);
      return;
    }
    const { name } = MAPS.find(({ id }) => id === said.map);
    show("asking", `Joining the match on ${name}…${others ? ` You're ${said.name}` : ""}`);
    try {
      // The one who started a match together chose its map, which needn't be this player's.
      if (!maps.has(said.map)) {
        $("busy").hidden = true;
        $("progress").hidden = false;
        await fetchMap(said.map, progress);
        if (match !== socket) return;
        $("progress").hidden = true;
        $("busy").hidden = false;
      }
      step = 0;
      await doing(STEPS[engine ? 1 : 0]);
      if (match !== socket) return;
      if (engine) {
        give(engine.FS, said.map);
        engine._Innby_Rest(0);
        engine._Innby_Join();
      } else {
        await startEngine(said.map);
      }
      // Not before: until then the engine is still in the match before.
      if (match === socket) state = "joining";
    } catch (error) {
      console.error(error);
      if (match !== socket) return;
      end({ error: "failed" });
      socket.close();
      if (!engine && !files) show("idle", "The game couldn't be started.", "Try again");
    }
  }, {
    // The match is at the first seat, and the only one this side knows of.
    packet: (packet) => received.push([0, packet]),
    asks: { together: others, map: chosen() },
  });
  match = socket;
}

/** Follows the engine into the match, and says how far it's come, or that it went wrong. */
function follow() {
  const now = engine._Innby_Step();
  if (now === step) return;
  // It's out again before it was in.
  if (now === 0) {
    const socket = match;
    end({ error: "failed" });
    socket.close();
    return;
  }
  step = now;
  if (step < STEPS.length) doing(STEPS[step]);
  else play();
}

/** The engine's gone, as when the browser hasn't what it needs: the next is a new one. */
function stopped() {
  if (!engine && !match) return;
  const socket = match;
  match = engine = null;
  socket?.close();
  freeMouse?.();
  show("idle", "The game stopped.", "Try again");
  $("step").textContent = trouble;
}
addEventListener("error", ({ error }) => { if (error instanceof WebAssembly.RuntimeError) stopped(); });

/** Goes on with a match once the player's in it, if they're still there to play it. */
function play() {
  engine._Innby_MouseSpeed(Number($("speed").value));
  engine._Innby_Mute(0);
  show("playing", "");
  if (touch ? document.hidden : document.pointerLockElement !== canvas) leave();
}

function leave() {
  engine._Innby_Mute(1);
  show("away", "The match goes on without you", "Back to it");
}

const count = (frags) => `${frags} ${frags === 1 ? "frag" : "frags"}`;

/** What the server had to say last: the player's frags, everyone's, or why there are none. */
function end({ score, saved, together: standings, error, ...table }) {
  match = null;
  // The server let go of the player's place, since they never came.
  if (error === "no score" && ["asking", "joining"].includes(state)) error = "late";
  if (engine) {
    // The last of the match stays in the picture, quietly.
    engine._Innby_Mute(1);
    setTimeout(() => { if (!match) engine?._Innby_Rest(1); }, 500);
  }
  if (standings) {
    show("ready", "That was the match", "Play alone");
    $("standings").append(...standings.map(({ name, frags, you }) => {
      const line = document.createElement("li");
      line.textContent = `${name}${you ? " (you)" : ""}: ${count(frags)}`;
      return line;
    }));
  } else if (score === undefined) {
    show("ready", REASONS[error] ?? "The match couldn't be played.", "Play alone");
    $("step").textContent = trouble;
  } else {
    show("ready", count(score), "Play again");
  }
  freeMouse?.();
  if (!who.token || score === undefined) return;
  if (saved) showScores($("scores"), $("note"), table, who);
  else $("note").textContent = "Your score couldn't be saved.";
}

start.addEventListener("click", async () => {
  if (state === "idle") {
    try {
      await load();
    } catch (error) {
      console.error(error);
      show("idle", "The game couldn't be loaded.", "Try again");
    }
    return;
  }
  if (state === "ready") others = false;
  await goOn();
});
together.addEventListener("click", () => {
  others = true;
  goOn();
});

/**
 * To a match, or back to it. Unless it's by touch, match and mouse go together: the browser
 * says below when it has the mouse, or here that it won't, as for a moment after Esc.
 */
async function goOn() {
  if (touch) {
    if (state === "away") play();
    else join();
    return;
  }
  try {
    await lockMouse();
  } catch {
    $("status").textContent = "The browser kept the mouse. Try again in a second.";
  }
}

document.addEventListener("pointerlockchange", () => {
  const locked = document.pointerLockElement === canvas;
  if (locked && state === "ready") join();
  else if (locked && state === "away") play();
  else if (!locked && state === "playing") leave();
});

// By touch, the player leaves with the button, or as they'd leave any page: for another, or
// out of the full screen.
$("leave").addEventListener("click", leave);
document.addEventListener("visibilitychange", () => {
  if (touch && document.hidden && state === "playing") leave();
});

setInterval(() => {
  if (state === "joining" && engine) follow();
}, 50);

// The engine listens to every key on the page and keeps it from doing anything else, so
// it hears them only in a match, but for letting go of those it saw pressed. Never Esc,
// which opens its own menu: the browser frees the mouse on it.
const held = new Set();
for (const kind of ["keydown", "keypress", "keyup"]) {
  addEventListener(kind, (event) => {
    if (kind === "keyup" && held.delete(event.code)) return;
    if (state !== "playing" || event.code === "Escape") event.stopImmediatePropagation();
    else if (kind === "keydown") held.add(event.code);
  }, true);
}

$("full").addEventListener("click", () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else stage.requestFullscreen().catch(() => {});
});
document.addEventListener("fullscreenchange", () => {
  $("full").textContent = document.fullscreenElement ? "Leave full screen" : "Full screen";
  if (touch && !document.fullscreenElement && state === "playing") leave();
  // It came once the match was over already.
  else fill();
});

if (!gl) {
  show("idle", "This browser can't draw it: it needs WebGL 2.");
  $("step").textContent = refused;
}
scores(who).then((table) => showScores($("scores"), $("note"), table, who));
