// The controls for a touch screen: what two thumbs on a pad have the engine do.
import assert from "node:assert/strict";
import { test } from "node:test";

import { REACH, thumbs, TURN } from "../page/touch.js";

/** A pad 800 by 400 pixels, which keeps what it has the engine do in `told`. */
function pad() {
  const told = [];
  const tell = (what) => (...how) => told.push([what, ...how]);
  const target = Object.assign(new EventTarget(), {
    dataset: {},
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 800 }),
    setPointerCapture() {},
  });
  const stick = { classList: { toggle() {} }, style: { setProperty() {} } };
  const letGo = thumbs(target, stick, { walk: tell("walk"), look: tell("look"), press: tell("press") });
  /** A finger on the pad, or on the button with a key. */
  const finger = (kind, pointerId, clientX, clientY, key) => {
    const event = Object.assign(new Event(`pointer${kind}`), { pointerId, clientX, clientY });
    if (key) Object.defineProperty(event, "target", { value: { dataset: { key } } });
    target.dispatchEvent(event);
    return told.splice(0);
  };
  return { finger, letGo: () => (letGo(), told.splice(0)) };
}

test("the left thumb walks, at full speed from its reach on, and stops when it's lifted", () => {
  const { finger } = pad();
  assert.deepEqual(finger("down", 1, 100, 300), []);
  assert.deepEqual(finger("move", 1, 100, 300 - REACH / 2), [["walk", 0.5, 0]]);
  assert.deepEqual(finger("move", 1, 100 + REACH, 300 - 2 * REACH), [["walk", 1, 0.5]]);
  // Past the middle it's still the thumb that walks.
  assert.deepEqual(finger("move", 1, 600, 300), [["walk", -0, 1]]);
  assert.deepEqual(finger("up", 1, 600, 300), [["walk", 0, 0]]);
  assert.deepEqual(finger("move", 1, 610, 300), []);
});

test("the right thumb looks around, on a button too, while the left one walks", () => {
  const { finger } = pad();
  finger("down", 1, 100, 300);
  assert.deepEqual(finger("down", 2, 700, 300, "13"), [["press", 13, 1]]);
  assert.deepEqual(finger("move", 2, 690, 302, "13"), [["look", -10 * TURN, 2 * TURN]]);
  assert.deepEqual(finger("move", 1, 100, 300 + REACH), [["walk", -1, 0]]);
  assert.deepEqual(finger("up", 2, 690, 302), [["press", 13, 0]]);
  // A finger moves by less than a pixel at a time when it's slow, and none of that is lost.
  finger("down", 3, 500, 100);
  const slow = Array.from({ length: 10 }, (_, i) => finger("move", 3, 500 + (i + 1) / 10, 100)[0]);
  assert.equal(slow.reduce((sum, [, right]) => sum + right, 0), TURN);
});

test("leaving the match lets go of everything", () => {
  const { finger, letGo } = pad();
  finger("down", 1, 100, 300);
  finger("down", 2, 700, 300, "32");
  assert.deepEqual(letGo(), [["walk", 0, 0], ["press", 32, 0]]);
  assert.deepEqual(finger("up", 2, 700, 300), []);
  assert.deepEqual(letGo(), []);
});
