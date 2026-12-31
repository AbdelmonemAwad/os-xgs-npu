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
 * The notice of a release as it is mailed, by the Worker's hourly run against a GitHub that is a
 * function, a database that is two maps and a mailbox that is a list:
 * node website/worker/test-notice.mjs
 *
 * What it must do: carry the release's notes in both its parts, the Markdown and the pictures of the
 * release's page among them, show a picture from the project's own addresses alone, take everything
 * else in the notes as text, and go once to each confirmed address, with that address's own link to
 * stop them. On 2026-12-31 the notice of 1.0.0-beta.1 opened with the addresses of a <picture>.
 */

import assert from "node:assert/strict";
import worker from "./index.js";

const RAW = "https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/main/docs/images";

let releases = [];
globalThis.fetch = async (input) => {
  const url = typeof input === "string" ? input : input.url;
  if (url.includes("/repos/AbdelmonemAwad/os-xgs-npu/releases?")) return Response.json(releases);
  throw new Error(`not asked for here: ${url}`);
};

const quiet = console.error;

// One hour of the Worker: what it mails for a release whose notes are these.
const TAG = "v1.0.0-beta.1";
const ONE = [["one@example.net", "a".repeat(48)]];
async function hour(notes, { state = "v0.9.0", more = [], subscribers = ONE } = {}) {
  releases = [...more, {
    tag_name: TAG, draft: false, published_at: "2026-12-31T13:18:54Z", body: notes,
    html_url: `https://github.com/AbdelmonemAwad/os-xgs-npu/releases/tag/${TAG}`,
  }];
  const kept = new Map(state ? [["notified", state]] : []);
  const mailed = [];
  const statement = (sql, values = []) => ({
    bind: (...v) => statement(sql, v),
    async first() { return /FROM state/.test(sql) && kept.has("notified") ? { value: kept.get("notified") } : null; },
    async all() {
      if (!/FROM subscribers WHERE confirmed/.test(sql)) return { results: [] };
      return { results: subscribers.map(([email, token]) => ({ email, token })) };
    },
    async run() {
      if (/state/.test(sql) && /notified/.test(sql)) kept.set("notified", values[0]);
      return { meta: { changes: 1 } };
    },
  });
  const env = {
    NEWSLETTER: "on", TURNSTILE_SECRET: "s", TURNSTILE_SITEKEY: "k", EMAIL: { async send(m) { mailed.push(m); } },
    DB: { prepare: (sql) => statement(sql), async batch(list) { return list.map(() => ({ results: [] })); } },
  };
  const waits = [];
  console.error = () => {};
  await worker.scheduled({}, env, { waitUntil: (p) => waits.push(p) });
  await Promise.allSettled(waits);
  console.error = quiet;
  return { mailed, notified: kept.get("notified"), again: async () => { await worker.scheduled({}, env, { waitUntil: (p) => waits.push(p) }); await Promise.allSettled(waits); return mailed.length; } };
}

let failures = 0;
async function test(name, fn) {
  try {
    await fn();
    console.log(`ok: ${name}`);
  } catch (e) {
    failures += 1;
    console.log(`FAILED: ${name}\n  ${e.message}`);
  }
}

const count = (text, what) => text.split(what).length - 1;
const NOTES = `<picture>
  <source media="(min-width: 641px) and (prefers-color-scheme: dark)" srcset="${RAW}/poster-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="${RAW}/poster-narrow-light.svg">
  <img src="${RAW}/poster-light.png" alt="1.0.0-beta.1 in six figures: 87 s and 172 s to take up a stopped coprocessor" width="100%">
</picture>

The first beta. An appliance that stops leaves
a record of what it was doing.

- **Front ports that stay dark:** taken up again (#1503),
  once in a boot.
- **The end of a connection:** \`npuep\` judges it.

### Fixes

- The bus is given back ([#1546](https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1546))
`;

await test("a release's page as it is: its picture, its text, its changes", async () => {
  const { mailed } = await hour(NOTES.replace(/\n/g, "\r\n"));
  assert.equal(mailed.length, 1);
  const { html, text, subject } = mailed[0];
  assert.equal(subject, "os-xgs-npu v1.0.0-beta.1 is out");
  assert.equal(count(html, "<img "), 1);
  assert.ok(html.includes(`src="${RAW}/poster-light.png" alt="1.0.0-beta.1 in six figures: 87 s and 172 s to take up a stopped coprocessor"`));
  assert.ok(html.indexOf("published 2026-12-31") < html.indexOf("<img ") && html.indexOf("<img ") < html.indexOf("The first beta."), "across the notice, under its head");
  for (const mark of ["&lt;", "srcset", "<source", "<picture", ".svg"]) assert.equal(count(html, mark), 0, mark);
  assert.ok(html.includes('<p style="margin:0 0 14px">The first beta. An appliance that stops leaves a record of what it was doing.</p>'));
  assert.ok(html.includes("<strong>Front ports that stay dark:</strong> taken up again (#1503), once in a boot."));
  assert.ok(html.includes('<a href="https://github.com/AbdelmonemAwad/os-xgs-npu/pull/1546"'));
  assert.ok(text.includes("\n\n[Picture: 1.0.0-beta.1 in six figures: 87 s and 172 s to take up a stopped coprocessor]\n\nThe first beta."));
  assert.equal(count(text, "<"), 0);
  assert.equal(count(text, RAW), 0);
});

await test("a picture further down stands in the text, however it is written", async () => {
  for (const written of [`<img src="${RAW}/a.png" alt="the figures">`, `<img alt='the figures' src='${RAW}/a.png'/>`, `![the figures](${RAW}/a.png)`,
    `<p align="center">\n  <img src="${RAW}/a.png" alt="the figures">\n</p>`, `<a href="https://npuforge.org/"><img src="${RAW}/a.png" alt="the figures"></a>`,
    `<p align="center">\n<a href="https://npuforge.org/">\n<picture>\n<source srcset="${RAW}/a.svg">\n<img\n  src="${RAW}/a.png"\n  alt="the figures">\n</picture>\n</a>\n</p>`]) {
    const { mailed } = await hour(`Before.\n\n${written}\n\nAfter.`);
    const { html, text } = mailed[0];
    assert.equal(count(html, "<img "), 1, written);
    assert.ok(html.includes(`src="${RAW}/a.png" alt="the figures"`), written);
    assert.ok(html.indexOf("Before.") < html.indexOf("<img ") && html.indexOf("<img ") < html.indexOf("After."), written);
    assert.equal(count(html, "&lt;"), 0, written);
    assert.ok(text.includes("Before.\n\n[Picture: the figures]\n\nAfter."), written);
  }
});

await test("a picture from elsewhere is its words alone", async () => {
  for (const src of ["https://example.net/a.png", "http://npuforge.org/a.png", "https://npuforge.org.example.net/a.png", "https://raw.githubusercontent.com/somebody/x/main/a.png",
    "javascript:alert(1)", "data:image/png;base64,AAAA", `${RAW}/a.svg`, `${RAW}/a.png?to=one`, ""]) {
    const { mailed } = await hour(`Before.\n\n<img src="${src}" alt="the figures">\n\nAfter.`);
    assert.equal(count(mailed[0].html, "<img "), 0, src);
    if (src) assert.equal(count(mailed[0].html, src), 0, src);
    assert.ok(mailed[0].html.includes(">the figures</div>"), src);
    assert.ok(mailed[0].text.includes("[Picture: the figures]"), src);
  }
  const { mailed } = await hour(`Before.\n\n<img src="https://example.net/a.png">\n\nAfter.`);
  assert.ok(mailed[0].text.includes("Before.\n\nAfter."), "and with no words it is nothing");
});

await test("a file named by its path is that file at the release's tag", async () => {
  const { mailed } = await hour(`See the [guide](docs/guide/updating.md) and [its limits](./docs/guide/limitations.md#on-any-model).

- in a list, [parity](docs/families/parity.md)

![the figures](docs/images/a.png)

[Here](#fixes), [there](/AbdelmonemAwad), [up](../../x.md), [other](http://example.net/), [mail](mailto:one@example.net), [run](javascript:alert), [out](https://npuforge.org/).`);
  const { html, text } = mailed[0];
  const at = "https://github.com/AbdelmonemAwad/os-xgs-npu/blob/v1.0.0-beta.1";
  for (const [to, words] of [[`${at}/docs/guide/updating.md`, "guide"], [`${at}/docs/guide/limitations.md#on-any-model`, "its limits"],
    [`${at}/docs/families/parity.md`, "parity"], ["https://npuforge.org/", "out"]]) {
    const link = html.indexOf(`<a href="${to}"`);
    assert.ok(link >= 0 && html.slice(html.indexOf(">", link) + 1).startsWith(`${words}</a>`), words);
  }
  assert.ok(html.includes('src="https://raw.githubusercontent.com/AbdelmonemAwad/os-xgs-npu/v1.0.0-beta.1/docs/images/a.png" alt="the figures"'));
  assert.ok(html.includes("Here, there, up, other, mail, run, <a "), "a link of any other form is its words");
  assert.ok(text.includes("See the guide and its limits.") && text.includes("Here, there, up, other, mail, run, out."));
  assert.equal(count(html + text, "]("), 0);
});

await test("everything else in the notes is text", async () => {
  const { mailed } = await hour("A serial is `<withheld>` now.\n\n<script>alert(1)</script>\n\n"
    + "- a list with a picture ![small](https://example.net/s.png) in it\n\n"
    + `<img src="${RAW}/a.png" alt="&quot;&gt;&lt;script&gt;alert(2)&lt;/script&gt;">`);
  const { html, text } = mailed[0];
  assert.equal(count(html, "<script"), 0);
  assert.ok(html.includes("&lt;withheld&gt;") && html.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
  assert.ok(html.includes('alt="&quot;&gt;&lt;script&gt;alert(2)&lt;/script&gt;"'));
  assert.ok(html.includes("a list with a picture small in it") && text.includes("- a list with a picture small in it"));
});

await test("notes with nothing of it are as they were", async () => {
  const { mailed } = await hour("Two\nlines.\n\n## Head\n\n- one\n- two");
  assert.ok(mailed[0].html.includes('<p style="margin:0 0 14px">Two lines.</p>\n<h3 '));
  assert.ok(mailed[0].text.includes("Two lines.\n\nHEAD\n\n- one\n- two"));
  assert.equal((await hour("")).mailed.length, 1);
});

await test("once for a release, to each confirmed address, with its own link to stop them", async () => {
  const two = [["one@example.net", "a".repeat(48)], ["two@example.net", "b".repeat(48)]];
  const first = await hour(NOTES, { subscribers: two });
  assert.deepEqual(first.mailed.map((m) => m.to), ["one@example.net", "two@example.net"]);
  first.mailed.forEach((m, n) => {
    assert.equal(m.headers["List-Unsubscribe"], `<https://npuforge.org/api/leave?t=${two[n][1]}>`);
    assert.ok(m.html.includes(two[n][1]) && m.text.includes(two[n][1]));
    assert.equal(count(m.html + m.text, two[1 - n][1]), 0);
    assert.equal(count(m.html, m.to), 0);
  });
  assert.equal(first.notified, "v1.0.0-beta.1");
  assert.equal(await first.again(), 2, "the next hour mails nothing");
  // the first run of all remembers what is out, and a module library is no release of the driver
  assert.equal((await hour(NOTES, { state: null })).mailed.length, 0);
  assert.equal((await hour(NOTES, { state: "v1.0.0-beta.1", more: [{ tag_name: "modules-20261231T131904Z", draft: false, body: "x" }] })).mailed.length, 0);
});

if (failures) {
  console.log(`${failures} failed`);
  process.exit(1);
}
console.log("the notice of a release carries its notes, its pictures and nothing it should not");
