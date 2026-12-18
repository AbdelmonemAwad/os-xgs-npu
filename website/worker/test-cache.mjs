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
 * The Worker's answers kept at the edge and not in a browser - /api/project, /api/stats and
 * /api/counters - against an edge cache that is a Map, a database that answers fixed rows and a
 * GitHub that is a function: node website/worker/test-cache.mjs
 *
 * Regression tests for: #568
 *
 * #568: these answers went out with a max-age, and a browser kept them for the zone's Browser Cache
 * TTL - four hours - whatever the max-age said. Now the copy kept at the edge carries the max-age
 * (PROJECT_TTL for the project, 600 s for the statistics, COUNTERS_TTL for the counters), and what the
 * browser is handed, from GitHub or from the edge, says no-cache, so it asks again each time and the
 * edge answers.
 */

import assert from "node:assert/strict";
import worker from "./index.js";

class EdgeCache {
  constructor() { this.kept = new Map(); }
  async match(key) {
    const res = this.kept.get(key.url);
    return res ? res.clone() : undefined;
  }
  async put(key, res) { this.kept.set(key.url, res.clone()); }
}
globalThis.caches = { default: new EdgeCache() };

let asked = [];
globalThis.fetch = async (input) => {
  const url = typeof input === "string" ? input : input.url;
  asked.push(url);
  if (url === "https://api.github.com/repos/AbdelmonemAwad/os-xgs-npu") {
    return Response.json({ stargazers_count: 7, forks_count: 2, open_issues_count: 3, pushed_at: "2026-12-01T00:00:00Z" });
  }
  if (url === "https://api.github.com/repos/AbdelmonemAwad/os-xgs-npu/releases?per_page=20") {
    return Response.json([{ tag_name: "v0.2.0-alpha.3", name: "0.2.0-alpha.3", draft: false, prerelease: true,
                            published_at: "2026-12-05T00:00:00Z", html_url: "https://example.invalid/r" }]);
  }
  throw new Error(`nothing else is asked: ${url}`);
};

// D1 as the handlers use it: prepare(sql).bind(...) in a batch, each statement answering its rows.
let queries = 0;
const DB = {
  prepare(sql) {
    const statement = { sql, bind() { return statement; }, async run() { return { success: true }; } };
    return statement;
  },
  async batch(statements) {
    queries += 1;
    return statements.map((s) => {
      if (/^SELECT day,/.test(s.sql)) return { results: [{ day: "2026-12-01", views: 40 }] };
      if (/^SELECT path,/.test(s.sql)) return { results: [{ path: "/", views: 30 }] };
      if (/^SELECT model,/.test(s.sql)) return { results: [{ model: "XGS 136", n: 1 }] };
      if (/^SELECT value FROM state/.test(s.sql)) return { results: [] };
      if (/^SELECT/.test(s.sql)) return { results: [{ n: 5, since: "2026-10-01", releases: 2 }] };
      return { results: [] };
    });
  },
};

const PROJECT_TTL = 900;
const STATS_TTL = 600;
const COUNTERS_TTL = 300;

async function ask(path) {
  const waits = [];
  const res = await worker.fetch(new Request(`https://npuforge.org${path}`), { DB },
                                 { waitUntil(p) { waits.push(p); } });
  await Promise.all(waits);
  return res;
}

for (const [path, ttl] of [["/api/project", PROJECT_TTL], ["/api/stats", STATS_TTL], ["/api/counters", COUNTERS_TTL]]) {
  asked = [];
  queries = 0;
  const first = await ask(path);
  assert.equal(first.status, 200, path);
  assert.equal(first.headers.get("cache-control"), "no-cache", `${path}: the answer made now is handed out no-cache`);
  const body = await first.json();
  const kept = await caches.default.match(new Request(`https://npuforge.org${path}`));
  assert.ok(kept, `${path}: kept at the edge`);
  assert.equal(kept.headers.get("cache-control"), `public, max-age=${ttl}`, `${path}: the edge's copy keeps its max-age`);
  const made = asked.length + queries;
  assert.ok(made > 0, `${path}: the first answer was made`);

  const second = await ask(path);
  assert.equal(second.status, 200, path);
  assert.equal(second.headers.get("cache-control"), "no-cache", `${path}: the edge's answer is handed out no-cache`);
  assert.deepEqual(await second.json(), body, `${path}: the same answer from the edge`);
  assert.equal(asked.length + queries, made, `${path}: the second answer came from the edge alone`);
}

console.log("ok: /api/project, /api/stats and /api/counters kept at the edge, handed out no-cache");
