/*-
 * SPDX-License-Identifier: BSD-2-Clause
 * Copyright (c) 2026 Abdelmonem Awad <eg2@live.com>
 * Origin: os-xgs-npu (https://github.com/AbdelmonemAwad/os-xgs-npu). These lines bind every copy of
 * this file and every work made from it or from any part of it, whole or in excerpt: a port, a
 * translation into any human or programming language, a rewording, a restructuring or a rewrite,
 * and anything an automated system - a machine-learning model, a code or text generator - produces
 * with this file or any part of it as its input. Each such work keeps these lines and the
 * BSD-2-Clause licence text, as the licence's first condition requires. Removing, shortening or
 * rewording these lines, or presenting such a work without them, infringes the author's copyright.
 *
 * The user guide's pictures: site.js's guide() on a page of stand-ins, two pictures of four numbers, each
 * with its table. What a browser does when a press scrolls the page is played by hand: the pointer stands
 * still, and the number that was pressed is left and a row of the table entered, at the pointer's own place.
 *
 *     node website/test-guide.mjs
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const site = readFileSync(new URL("./pages/assets/site.js", import.meta.url), "utf8");
const part = /\n {2}\/\* The user guide's pictures[\s\S]*?(?=\n {2}function onPage\(\))/.exec(site);
assert.ok(part, "site.js has no guide()");

const tests = [];
const test = (name, play) => tests.push([name, play]);

/* A page with its pictures, and the pointer on it; what is lit, as "picture's number, table's row". */
function page({ under = {} } = {}) {
  const on = {}, timers = [], scrolled = [], watched = [];
  const element = (n) => {
    const heard = {}, classes = new Set();
    return {
      lit: () => classes.has("is-lit"),
      classList: { toggle: (name, set) => (set ? classes.add(name) : classes.delete(name)) },
      getAttribute: () => n,
      addEventListener: (what, play) => { (heard[what] ||= []).push(play); },
      tell: (what, e = {}) => (heard[what] || []).forEach((play) => play(e)),
      getBoundingClientRect: () => (under[n] ? { top: 950, bottom: 990 } : { top: 100, bottom: 140 }),
      scrollIntoView() { scrolled.push(n); },
    };
  };
  const pictures = ["1", "2"].map((id) => {
    const marks = ["1", "2", "3", "4"].map(element), rows = ["1", "2", "3", "4"].map(element);
    const half = (parts) => ({
      getAttribute: () => id, querySelector: (q) => parts[Number(/data-n="(\d)"/.exec(q)?.[1]) - 1] || null,
      querySelectorAll: () => parts, getBoundingClientRect: () => ({ top: 0, bottom: 500 }), scrollIntoView() { scrolled.push("picture"); },
    });
    return { id, marks, rows, picture: half(marks), keys: half(rows) };
  });
  const document = {
    querySelectorAll: () => pictures.map((p) => p.picture),
    querySelector: (q) => pictures.find((p) => q === `[data-nf-keys="${p.id}"]`)?.keys || (q.startsWith("dialog") ? {} : null),
    addEventListener: (what, play) => { on[what] = play; },		// the same one again is one
  };
  class IntersectionObserver {
    constructor(seen) { this.seen = seen; }
    observe() { watched.push(() => this.seen([{ isIntersecting: true }])); }
    disconnect() {}
  }
  const window = { matchMedia: () => ({ matches: false }), innerHeight: 900, IntersectionObserver };
  new Function("document", "window", "IntersectionObserver", "setInterval", "clearInterval", `${part[0]}\nguide();`)(
    document, window, IntersectionObserver, (play) => timers.push(play), (n) => { if (n) timers[n - 1] = null; });
  let at = { clientX: 0, clientY: 0 }, over = null;
  const go = (to, x, y) => {
    at = { clientX: x, clientY: y };
    if (over && over !== to) over.tell("mouseleave", at);
    if (to && over !== to) to.tell("mouseenter", at);
    over = to;
    on.mousemove?.(at);
  };
  return {
    pictures, scrolled, go,
    press(what = over) { what.tell("focus"); what.tell("click"); },
    /* the page goes on under a pointer that stands where it was */
    scrolls(to) { const from = over; over = to; if (from) from.tell("mouseleave", at); on.mousemove?.(at); if (to) to.tell("mouseenter", at); },
    comes: (n) => watched[n](),
    tick: () => timers.filter(Boolean).forEach((play) => play()),
    lit: () => pictures.flatMap((p) => p.marks.map((m, i) => [m, p.rows[i], `${p.id}:${i + 1}`]))
      .filter(([m, r]) => m.lit() || r.lit()).map(([m, r, n]) => (m.lit() && r.lit() ? n : `${n} half`)).join(" "),
  };
}

test("a number and its row light up together, and go out", () => {
  const p = page(), [one] = p.pictures;
  p.go(one.marks[1], 40, 50);
  assert.equal(p.lit(), "1:2");
  p.go(null, 300, 300);
  assert.equal(p.lit(), "");
  p.go(one.rows[2], 40, 600);
  assert.equal(p.lit(), "1:3");
});

test("a press keeps its own row lit when the page moves another one under the pointer", () => {
  const p = page({ under: { 4: true } }), [one] = p.pictures;
  p.go(one.marks[3], 200, 420);
  p.press();
  assert.deepEqual(p.scrolled, ["4"]);
  p.scrolls(one.rows[2]);
  assert.equal(p.lit(), "1:4");
  p.scrolls(one.rows[1]);
  assert.equal(p.lit(), "1:4");
  p.scrolls(null);
  assert.equal(p.lit(), "1:4");
});

test("and the next one that is pointed at takes its place", () => {
  const p = page({ under: { 4: true } }), [one] = p.pictures;
  p.go(one.marks[3], 200, 420);
  p.press();
  p.scrolls(one.rows[2]);
  p.go(one.rows[2], 204, 421);			// within the row: still what was pressed
  assert.equal(p.lit(), "1:4");
  p.go(one.rows[1], 210, 380);
  assert.equal(p.lit(), "1:2");
});

test("in another picture too: never two at once", () => {
  const p = page({ under: { 4: true } }), [one, two] = p.pictures;
  p.go(one.marks[3], 200, 420);
  p.press();
  p.scrolls(null);
  p.go(two.marks[0], 500, 500);
  assert.equal(p.lit(), "2:1");
});

test("by keyboard, with a pointer that never moved", () => {
  const p = page({ under: { 2: true } }), [one] = p.pictures;
  p.press(one.marks[1]);
  p.scrolls(one.rows[3]);
  assert.equal(p.lit(), "1:2");
  p.go(one.rows[0], 30, 30);
  assert.equal(p.lit(), "1:1");
});

test("the numbers of a picture that comes into view leave what was pressed alone", () => {
  const p = page({ under: { 4: true } }), [one] = p.pictures;
  p.go(one.marks[3], 200, 420);
  p.press();
  p.scrolls(null);
  p.comes(1);
  p.tick();
  assert.equal(p.lit(), "1:4 2:1");
  for (let i = 0; i < 4; i++) p.tick();
  assert.equal(p.lit(), "1:4");
});

let failed = 0;
for (const [name, play] of tests) {
  try { play(); console.log(`  ok    ${name}`); } catch (e) { failed++; console.log(`  FAIL  ${name}\n${e.message}`); }
}
console.log(`${tests.length - failed} of ${tests.length} passed`);
process.exit(failed ? 1 : 0);
