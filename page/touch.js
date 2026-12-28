// What a touch screen has in place of a mouse and keys: the left thumb walks, from wherever
// it comes down, and the right one looks around, also while it holds a button, and shoots by
// tapping. The buttons are in index.html, each with the key it presses.

/** How far the left thumb moves for full speed, in pixels: small enough not to stretch it. */
export const REACH = 48;
/** How far a mouse moves for as much as a thumb does, which has far less room for it. */
export const TURN = 4;
/** The key a tap presses, which is the Shoot button's. */
export const SHOOT = 13;
/** How long a tap may take, in milliseconds, and how far it may slip, in pixels. */
export const TAP_MS = 250;
export const TAP_SLIP = 12;

/**
 * Has the thumbs on `pad` play: `walk(forward, right)` from -1 to 1, `look(right, down)` as
 * a mouse moved, and `press(key, down)`. Gives what lets go of it all.
 */
export function thumbs(pad, stick, { walk, look, press }) {
  // The fingers on the pad, by the browser's id for each: where the walking one came down,
  // where another was last, and the button under it, or else where and when it came down.
  const down = new Map();

  const at = ({ clientX, clientY }) => ({ x: Math.round(clientX * TURN), y: Math.round(clientY * TURN) });
  // The stick's picture is under the thumb while it walks, and in its corner otherwise.
  function draw(finger, x = 0, y = 0) {
    stick.classList.toggle("held", Boolean(finger));
    for (const [name, value] of Object.entries({ left: finger?.x, top: finger?.y, x, y })) {
      stick.style.setProperty(`--${name}`, `${value ?? 0}px`);
    }
  }

  function lift(id) {
    const finger = down.get(id);
    if (!down.delete(id)) return;
    if (finger.key) press(finger.key, 0);
    if (finger.walks) {
      walk(0, 0);
      draw();
    }
  }

  pad.addEventListener("pointerdown", (event) => {
    const key = Number(event.target.dataset.key);
    const { left, top, width } = pad.getBoundingClientRect();
    const walks = !key && event.clientX < left + width / 2 && ![...down.values()].some((finger) => finger.walks);
    // The pad hears of a finger until it's lifted, wherever it goes.
    pad.setPointerCapture(event.pointerId);
    const finger = walks ? { walks, x: event.clientX - left, y: event.clientY - top } : { key, ...at(event) };
    if (!walks && !key) finger.tap = { ...at(event), since: event.timeStamp };
    down.set(event.pointerId, finger);
    if (walks) draw(finger);
    if (key) press(key, 1);
  });

  pad.addEventListener("pointermove", (event) => {
    const finger = down.get(event.pointerId);
    if (!finger) return;
    if (finger.walks) {
      const { left, top } = pad.getBoundingClientRect();
      const [right, back] = [(event.clientX - left - finger.x) / REACH, (event.clientY - top - finger.y) / REACH];
      // The same way, however far beyond its reach the thumb is.
      const over = Math.max(1, Math.abs(right), Math.abs(back));
      walk(-back / over, right / over);
      const round = Math.max(1, Math.hypot(right, back)) / REACH;
      draw(finger, right / round, back / round);
    } else {
      const { x, y } = at(event);
      look(x - finger.x, y - finger.y);
      Object.assign(finger, { x, y });
      // Once it has gone further it's aiming, even if it comes back.
      if (finger.tap && Math.hypot(x - finger.tap.x, y - finger.tap.y) > TAP_SLIP * TURN) finger.tap = null;
    }
  });

  pad.addEventListener("pointerup", (event) => {
    const { tap, x, y } = down.get(event.pointerId) ?? {};
    lift(event.pointerId);
    // Another finger on the Shoot button is shooting already, and this would stop it.
    if (!tap || event.timeStamp - tap.since > TAP_MS || [...down.values()].some(({ key }) => key === SHOOT)) return;
    // At what was aimed at when the finger came down, however it slipped.
    if (x !== tap.x || y !== tap.y) look(tap.x - x, tap.y - y);
    // The engine shoots once for a key that's let go of at once.
    press(SHOOT, 1);
    press(SHOOT, 0);
  });
  pad.addEventListener("pointercancel", (event) => lift(event.pointerId));
  return () => [...down.keys()].forEach(lift);
}
